"""Verify the documented signed webhook-to-email example without network calls."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_workflow import run
from email_render import render_email
from pipeline import run_example


class OfflineWorkflowTests(unittest.TestCase):
    def test_documented_signed_request_and_email(self):
        result = run()
        self.assertEqual(result['webhook'], {'http_status': '202 Accepted', 'body': {'status': 'queued'}})
        self.assertEqual(result['selected_wine_ids'], ['a01', 'a02', 'a03'])
        self.assertEqual(result['delivery_state'], 'provider_accepted')
        self.assertEqual(result['attempt'], 1)
        self.assertEqual(result['provider_reference'], 'sample-message')
        self.assertEqual(result['email_html'], render_email(run_example()['recommendations']))
