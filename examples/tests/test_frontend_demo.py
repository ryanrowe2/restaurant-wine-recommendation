"""Offline WSGI, catalog, renderer and boundary regression tests."""
import io
import re
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from demo import create_app, DEFAULTS, MAX_BODY, recommend
from email_render import render_email
from pipeline import load_catalog, run_example, ContractError, CatalogDataError, format_eligible


class Parser(HTMLParser):
    def __init__(self, body):
        super().__init__(); self.elements=[]; self.feed(body)
    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


class FrontendDemoTests(unittest.TestCase):
    def setUp(self):
        self.catalog = load_catalog()
        self.app = create_app(self.catalog)

    def request(self, method='GET', data=None, *, raw=None, path='/', content_type='application/x-www-form-urlencoded', length=None):
        body = urlencode(data, doseq=True).encode() if raw is None and data is not None else (raw or b'')
        state = {}
        def start(status, headers): state.update(status=status, headers=dict(headers))
        payload = b''.join(self.app({'REQUEST_METHOD':method, 'PATH_INFO':path,
            'CONTENT_TYPE':content_type, 'CONTENT_LENGTH':str(len(body)) if length is None else length,
            'wsgi.input':io.BytesIO(body)}, start))
        self.assertEqual(int(state['headers']['Content-Length']), len(payload))
        return state['status'], state['headers'], payload.decode('utf-8')

    def ids(self, body): return re.findall(r'data-wine-id="([^\"]+)"', body)
    def post(self, **changes): return self.request('POST', dict(DEFAULTS, **changes))

    def test_default_matches_actual_example(self):
        status, _, body = self.request()
        self.assertEqual(status, '200 OK')
        recs=run_example()['recommendations']
        self.assertEqual(self.ids(body), ['a01','a02','a03'])
        self.assertEqual(self.ids(body), [r['wine_id'] for r in recs])
        self.assertEqual([r['description'] for r in recs], [
            'Pairs well with red meat and matches your preference for bold, spicy wines.',
            'A bold wine that pairs well with red meat.',
            'A semi-dry rosé available by the glass.',
        ])
        for record in recs:
            self.assertIn(record['description'],body)

    def test_match_explanation_uses_actual_catalog_and_tiers(self):
        _, _, body = self.request()
        self.assertIn('We found 4 wines available by the glass at Valley Table.', body)
        self.assertIn('Closest match', body)
        self.assertIn('Similar match', body)
        self.assertIn('Alternative', body)
        self.assertIn('Red · semi-dry · no required taste characteristics', body)
        self.assertIn('Technical selection details', body)
        self.assertEqual(self.ids(body), ['a01', 'a02', 'a03'])
        self.assertNotIn('Copper Summit', body)
        self.assertNotIn('Deterministic catalog ranking', body)

    def test_explanation_adapts_to_other_restaurant(self):
        _, _, body = self.post(venue='venue_b', category='white', pairing='fish', characteristics=('fresh',))
        self.assertIn('We found 3 wines available by the glass at Harbor House.', body)
        self.assertIn('Tideglass', body)
        self.assertNotIn('Juniper Ridge', body)

    def test_all_fields_present(self):
        _, _, body = self.request(); parsed=Parser(body)
        names={attrs.get('name') for tag,attrs in parsed.elements if tag in ('input','select')}
        self.assertEqual(names, set(DEFAULTS))

    def test_venue_isolation(self):
        for venue in ('venue_a','venue_b'):
            status, _, body = self.post(venue=venue)
            self.assertEqual(status,'200 OK')
            self.assertEqual(len(self.ids(body)),3)
            self.assertTrue(set(self.ids(body)) <= {w.wine_id for w in self.catalog if w.restaurant_id==venue})

    def test_serving_format_never_relaxes(self):
        for fmt in ('glass','bottle','either'):
            _, _, body=self.post(serving_format=fmt)
            eligible={w.wine_id for w in self.catalog if w.restaurant_id=='venue_a' and format_eligible(w,fmt)}
            self.assertEqual(len(self.ids(body)),3)
            self.assertTrue(set(self.ids(body)) <= eligible)

    def test_preference_changes_run_engine(self):
        values=dict(DEFAULTS, venue='venue_b', category='white', pairing='fish', characteristics=('fresh',))
        _, _, body=self.request('POST', values)
        recs,_=recommend(values,self.catalog)
        self.assertEqual(self.ids(body),[r['wine_id'] for r in recs])
        self.assertEqual(self.ids(body)[0],'b01')

    def test_no_descriptors_accepted(self):
        status, _, body=self.post(characteristics=())
        self.assertEqual(status,'200 OK');self.assertEqual(len(self.ids(body)),3)

    def test_sparse_catalog_shows_notice(self):
        status, _, body=self.post(venue='venue_sparse')
        self.assertEqual(status,'200 OK');self.assertEqual(self.ids(body),[])
        self.assertIn('We could not find three wines at this restaurant for your selected serving format.',body)
        self.assertIn('Please ask your server about other wines on the menu.',body)
        self.assertNotIn('No recommendations have been invented',body)

    def test_unknown_venue_rejected(self): self.assertEqual(self.post(venue='other')[0],'400 Bad Request')
    def test_unknown_option_rejected(self): self.assertEqual(self.post(serving_format='other')[0],'400 Bad Request')
    def test_unknown_characteristic_rejected(self): self.assertEqual(self.post(characteristics=('unlisted',))[0],'400 Bad Request')
    def test_duplicate_characteristic_rejected(self): self.assertEqual(self.post(characteristics=('bold','bold'))[0],'400 Bad Request')
    def test_duplicate_scalar_rejected(self): self.assertEqual(self.post(venue=('venue_a','venue_b'))[0],'400 Bad Request')
    def test_unknown_field_rejected(self): self.assertEqual(self.post(recipient='unused')[0],'400 Bad Request')
    def test_missing_field_rejected(self): self.assertEqual(self.request('POST',{'venue':'venue_a'})[0],'400 Bad Request')
    def test_oversize_rejected(self): self.assertEqual(self.request('POST',raw=b'x'*(MAX_BODY+1))[0],'400 Bad Request')
    def test_bad_length_rejected(self):
        for length in ('','-1',' 1','999999999999999'):
            self.assertEqual(self.request('POST',raw=b'x',length=length)[0],'400 Bad Request')
    def test_truncated_request_rejected(self): self.assertEqual(self.request('POST',raw=b'a=b',length='10')[0],'400 Bad Request')
    def test_invalid_utf8_rejected(self): self.assertEqual(self.request('POST',raw=b'category=\xff')[0],'400 Bad Request')
    def test_wrong_media_type_rejected(self): self.assertEqual(self.request('POST',DEFAULTS,content_type='application/json')[0],'400 Bad Request')
    def test_route_and_method_restriction(self):
        self.assertEqual(self.request(path='/webhook/anything')[0],'404 Not Found')
        status,headers,_=self.request('PUT');self.assertEqual(status,'405 Method Not Allowed');self.assertEqual(headers['Allow'],'GET, POST')
    def test_security_headers(self):
        _,h,_=self.request();self.assertEqual(h['Cache-Control'],'no-store');self.assertEqual(h['X-Content-Type-Options'],'nosniff')
        self.assertIn("default-src 'none'",h['Content-Security-Policy']);self.assertIn("form-action 'self'",h['Content-Security-Policy'])
    def test_reflected_markup_rejected(self):
        status,_,body=self.post(venue='<script>alert(1)</script>');self.assertEqual(status,'400 Bad Request');self.assertNotIn('alert(1)',body)
    def test_catalog_failure_is_generic(self):
        with patch('demo.recommend',side_effect=CatalogDataError('sensitive detail')):
            status,_,body=self.request();self.assertEqual(status,'503 Service Unavailable');self.assertNotIn('sensitive detail',body)
    def test_actual_email_preview_matches_renderer(self):
        _,_,body=self.request();iframes=[attrs for tag,attrs in Parser(body).elements if tag=='iframe']
        self.assertEqual(len(iframes),1);self.assertIn('sandbox',iframes[0]);self.assertEqual(iframes[0]['srcdoc'],render_email(run_example()['recommendations']))
    def test_no_external_asset_or_script(self):
        _,_,body=self.request();self.assertNotIn('https://',body);self.assertNotIn('http://',body)
        self.assertNotIn('<script',body.lower());self.assertNotIn('mailto:',body.lower())
    def test_credential_free_no_provider_import(self):
        source=(Path(__file__).resolve().parents[1]/'demo.py').read_text()
        self.assertNotRegex(source,r'(?m)^(?:import|from) (?:providers|delivery|runtime|webapp|worker)\b')


class EmailRendererTests(unittest.TestCase):
    def setUp(self): self.records=run_example()['recommendations']
    def test_rank_and_fields(self):
        body=render_email(self.records)
        for i,record in enumerate(self.records,1):
            self.assertIn(f'<h2>{i}. {record["wine_name"]}</h2>',body)
            for key in ('origin','pronunciation','description'): self.assertIn(record[key],body)
    def test_email_dividers_and_balanced_body_padding(self):
        elements = Parser(render_email(self.records)).elements
        sections = [attrs['style'] for tag, attrs in elements if tag == 'section']
        self.assertEqual(sections, [
            'padding:22px 4px;',
            'border-top:3px solid #80003d;padding:22px 4px;',
            'border-top:3px solid #80003d;padding:22px 4px;',
        ])
        self.assertIn(('td', {'style': 'padding:8px 26px;'}), elements)
        self.assertTrue(any(tag == 'td' and attrs.get('style', '').startswith('border-top:4px solid #80003d;') for tag, attrs in elements))
    def test_notice(self):
        body=render_email([]);self.assertIn('could not find three wines available',body.lower());self.assertNotIn('<h2>',body)
    def test_bad_counts(self):
        for records in (None,{},self.records[:1],self.records[:2],self.records+[self.records[0]]):
            with self.assertRaises(ContractError): render_email(records)
    def test_missing_extra_wrong_type_fields(self):
        for bad in ({},dict(self.records[0],extra='bad'),dict(self.records[0],wine_name=123)):
            with self.assertRaises(ContractError):render_email([bad,*self.records[1:]])
    def test_all_rendered_fields_escaped(self):
        bad=dict(self.records[0]);bad.update({k:'<script>"&</script>' for k in ('wine_name','origin','pronunciation','type','description')})
        body=render_email([bad,*self.records[1:]])
        self.assertNotIn('<script>',body);self.assertIn('&lt;script&gt;',body);self.assertIn('&quot;&amp;',body)
    def test_no_remote_assets_or_links(self):
        body=render_email(self.records);self.assertNotIn('http://',body);self.assertNotIn('https://',body);self.assertNotIn('mailto:',body)
        self.assertFalse(any(tag in ('script','img','a','iframe','form') for tag,_ in Parser(body).elements))


if __name__=='__main__': unittest.main()
