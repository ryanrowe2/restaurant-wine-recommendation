"""Check the release scanner's narrow raster exception in the full repository."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from release_gate import scan
from reviewed_screenshots import REVIEWED_SCREENSHOTS

class ScreenshotGateIntegrationTests(unittest.TestCase):
    def test_scanner_allows_only_exact_pinned_assets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for rel in REVIEWED_SCREENSHOTS:
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT / rel).read_bytes())
            self.assertEqual(scan(root), [])
            path.write_bytes(path.read_bytes() + b'extra')
            self.assertTrue(any(rel in issue and 'raster media not allowed' in issue for issue in scan(root)))

    def test_scanner_rejects_unapproved_raster_even_with_approved_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            rel = next(iter(REVIEWED_SCREENSHOTS))
            (root / 'unreviewed.png').write_bytes((ROOT / rel).read_bytes())
            self.assertTrue(any('unreviewed.png' in issue and 'raster media not allowed' in issue for issue in scan(root)))
