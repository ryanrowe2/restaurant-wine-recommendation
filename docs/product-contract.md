# Product contract

A guest supplies wine category, sweetness, taste characteristics, serving format and meal pairing. The integrated questionnaire also collects one email address. The application prepares three recommendations from the restaurant's eligible inventory or an availability notice.

## From questionnaire to queued request

The local browser form posts URL-encoded values to the demo. The integrated HTTP endpoint accepts a signed Typeform JSON submission at `POST /webhook/<form-alias>`. Here is a fictional payload for a configured form binding; generate the timestamp at submission time and sign the exact body using the configured form secret.

```json
{
  "event_type": "form_response",
  "form_response": {
    "form_id": "sample-form",
    "token": "sample-response-001",
    "submitted_at": "2026-12-04T20:00:00Z",
    "hidden": {"restaurant_id": "venue_a"},
    "answers": [{"type": "email", "email": "guest@example.com"}],
    "variables": [
      {"key":"wine_category","type":"text","text":"red"},
      {"key":"sweetness","type":"text","text":"dry"},
      {"key":"bold","type":"number","number":1},
      {"key":"spice","type":"number","number":1},
      {"key":"by_glass","type":"text","text":"true"},
      {"key":"by_bottle","type":"text","text":"false"},
      {"key":"pairing","type":"text","text":"red_meat"}
    ]
  }
}
```

Use a current UTC timestamp for a runnable request. The signature header is `Typeform-Signature` with `sha256=` followed by base64 of the HMAC-SHA256 digest of the exact request body. The server checks the configured form ID and restaurant mapping and parses the preferences. A new request returns HTTP 202 with:

```json
{"status":"queued"}
```

The worker then generates recommendations and submits the email. The webhook response is an acknowledgment rather than the recommendation payload. See [integration setup](../examples/README.md) and [ranking example](candidate-retrieval-and-ranking.md).

The recommendation array has exactly three distinct catalog records, each with wine_id, wine_name, pronunciation, origin, type and description. See [JSON contract](../examples/recommendation_contract.json). The no-inventory email contains no wine cards.

## Run the complete example locally

From the repository root, run `python examples/offline_workflow.py`. It creates temporary SQLite stores, signs a sample questionnaire, calls the actual WSGI endpoint, processes the request using simulated OpenAI and Postmark HTTP responses, and prints the acknowledgment, selected IDs, recorded provider acceptance and rendered email. No external service is contacted.
