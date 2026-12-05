"""Run one signed questionnaire through the webhook and worker with local provider doubles."""
import base64
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import hmac
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from catalog_store import CatalogStore
from delivery import EventStore
from pipeline import load_catalog
from providers import StructuredRecommender, PostmarkSender
from runtime import run_due
from webhook import FormBinding
from webapp import WebhookApp


class LocalResponse:
    status = 200

    def __init__(self, payload):
        self.body = io.BytesIO(json.dumps(payload).encode())

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.body.close()

    def read(self, limit):
        return self.body.read(limit)


def run():
    venue = 'venue_a'
    token = 'sample-response-001'
    recipient = 'guest@example.test'
    secret = os.urandom(32)
    variables = [{'key': key, 'type': 'text', 'text': value} for key, value in (
        ('wine_category', 'red'), ('sweetness', 'dry'), ('by_glass', 'true'),
        ('by_bottle', 'false'), ('pairing', 'red_meat'))]
    variables.extend({'key': tag, 'type': 'number', 'number': 1} for tag in ('bold', 'spice'))
    raw = json.dumps({'event_type': 'form_response', 'form_response': {
        'form_id': 'sample-form', 'token': token,
        'submitted_at': datetime.now(timezone.utc).isoformat(),
        'hidden': {'restaurant_id': venue},
        'answers': [{'type': 'email', 'email': recipient}],
        'variables': variables,
    }}).encode()
    signature = 'sha256=' + base64.b64encode(hmac.new(secret, raw, hashlib.sha256).digest()).decode()
    response = {}
    model_ids = []
    messages = []

    def model_response(request, timeout):
        payload = json.loads(request.data)
        ids = payload['response_format']['json_schema']['schema']['properties']['recommendations']['items']['properties']['wine_id']['enum']
        model_ids.extend(ids[:3])
        answer = {'recommendations': [{'wine_id': wine_id} for wine_id in model_ids]}
        return LocalResponse({'choices': [{'message': {'content': json.dumps(answer)}}]})

    def mail_response(request, timeout):
        message = json.loads(request.data)
        messages.append(message)
        return LocalResponse({'ErrorCode': 0, 'MessageID': 'sample-message', 'To': message['To']})

    def start_response(status, headers):
        response['http_status'] = status

    with TemporaryDirectory() as tmp:
        with closing(CatalogStore(Path(tmp) / 'catalog.sqlite3')) as catalog, closing(EventStore(Path(tmp) / 'events.sqlite3')) as events:
            catalog.replace_venue(venue, [wine for wine in load_catalog() if wine.restaurant_id == venue])
            app = WebhookApp(events, {'sample': FormBinding('sample-form', venue, secret)}, catalog=catalog)
            body = b''.join(app({'REQUEST_METHOD': 'POST', 'PATH_INFO': '/webhook/sample',
                'CONTENT_TYPE': 'application/json', 'CONTENT_LENGTH': str(len(raw)),
                'HTTP_TYPEFORM_SIGNATURE': signature, 'wsgi.input': io.BytesIO(raw)}, start_response))
            response['body'] = json.loads(body)
            if response['http_status'] != '202 Accepted':
                raise RuntimeError('Sample webhook did not queue the request')
            model = StructuredRecommender('offline-demo', opener=model_response)
            sender = PostmarkSender('offline-demo', 'sender@example.test', opener=mail_response)
            result = run_due(events, catalog, model, sender)
            state, attempt, reference = events.summary(token)
    return {'webhook': response, 'worker': result, 'selected_wine_ids': model_ids,
            'delivery_state': state, 'attempt': attempt, 'provider_reference': reference,
            'email_subject': messages[0]['Subject'], 'email_html': messages[0]['HtmlBody']}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
