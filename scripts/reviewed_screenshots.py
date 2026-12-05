"""Exact reviewed screenshot allowlist; no general raster-format exemption."""
from __future__ import annotations
import hashlib
from pathlib import Path

# Each pin corresponds to a visually reviewed, RGB re-encoded PNG containing
# only IHDR, IDAT and IEND chunks. Any new screenshot requires fresh review.
# Chromium 156.0.8078.4, rendered via local HTTP; source commit
# e44a66baf31dc01aa9cfdf5bcba7fb9f541bdf1a, Actions run 47454115222, artifact 15903971520.
REVIEWED_SCREENSHOTS = {
    'docs/screenshots/recommendation-demo.png': 'cbe3286a730eeb213d884233860bc5ce915383eb73a94c48115cbba9e9791595',
    'docs/screenshots/recommendation-email.png': '1ff7940faa25769dbb25169b62638a760da2c9ffa5e3404609dab72fb1cbf41d',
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
