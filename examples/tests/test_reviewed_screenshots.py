"""Regression checks for the exact-byte screenshot exception."""
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from reviewed_screenshots import REVIEWED_SCREENSHOTS, is_reviewed_screenshot

class ReviewedScreenshotTests(unittest.TestCase):
    def test_reviewed_assets_are_accepted(self):
        self.assertEqual(set(REVIEWED_SCREENSHOTS), {
            'docs/screenshots/availability-email.png',
            'docs/screenshots/recommendation-demo.png',
            'docs/screenshots/recommendation-email.png',
            'docs/screenshots/recommendation-mobile.png',
            'docs/screenshots/selection-explanation.png',
        })
        for rel, digest in REVIEWED_SCREENSHOTS.items():
            path = ROOT / rel
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)
            self.assertTrue(is_reviewed_screenshot(path, rel))

    def test_unknown_paths_are_rejected(self):
        rel = next(iter(REVIEWED_SCREENSHOTS))
        for candidate in ('other.png', rel.upper(), '../' + rel, rel + '.bak'):
            self.assertFalse(is_reviewed_screenshot(ROOT / rel, candidate))

    def test_modified_or_appended_bytes_are_rejected(self):
        rel = next(iter(REVIEWED_SCREENSHOTS))
        data = (ROOT / rel).read_bytes()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'changed.png'
            for bad in (data + b'trailing content', data[:-1], bytes([data[0] ^ 1]) + data[1:], b'not a PNG'):
                path.write_bytes(bad)
                self.assertFalse(is_reviewed_screenshot(path, rel))

    def test_other_reviewed_image_cannot_substitute(self):
        for first in REVIEWED_SCREENSHOTS:
            for second in REVIEWED_SCREENSHOTS:
                if first != second:
                    self.assertFalse(is_reviewed_screenshot(ROOT / first, second))

    def test_missing_file_rejected(self):
        rel = next(iter(REVIEWED_SCREENSHOTS))
        self.assertFalse(is_reviewed_screenshot(ROOT / 'missing.png', rel))

    def test_oversize_file_rejected(self):
        rel = next(iter(REVIEWED_SCREENSHOTS))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'large.png'
            path.write_bytes(b'x' * 2_000_001)
            self.assertFalse(is_reviewed_screenshot(path, rel))

    def test_symlink_rejected(self):
        rel = next(iter(REVIEWED_SCREENSHOTS))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'alias.png'
            try:
                path.symlink_to(ROOT / rel)
            except (OSError, NotImplementedError):
                self.skipTest('Symlinks unavailable on this system')
            self.assertFalse(is_reviewed_screenshot(path, rel))
