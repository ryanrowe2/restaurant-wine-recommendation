"""Exact reviewed screenshot allowlist; no general raster-format exemption."""
from __future__ import annotations
import hashlib
from pathlib import Path

# Each pin corresponds to a visually reviewed, RGB re-encoded PNG containing
# only IHDR, IDAT and IEND chunks. Any new screenshot requires fresh review.
REVIEWED_SCREENSHOTS = {
    'docs/screenshots/recommendation-demo.png': '2d5b21f415f2ea9ff8fc430a2c4c95c2f43d8f52b10502e51c3bb23297b953d2',
    'docs/screenshots/recommendation-email.png': '570dde327d2b1970ae26c06539ace86cf29312517f14c93c04a60ca7d5b40296',
 }

def is_reviewed_screenshot(path: Path, relative_path: str) -> bool:
    expected = REVIEWED_SCREENSHOTS.get(relative_path)
    if expected is None or path.is_symlink() or not path.is_file():
        return False
    try:
        with path.open('rb') as source:
            data = source.read(2_000_001)
        return len(data) <= 2_000_000 and hashlib.sha256(data).hexdigest() == expected
    except OSError:
        return False
