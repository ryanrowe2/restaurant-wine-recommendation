"""Exact reviewed screenshot allowlist; no general raster-format exemption."""
from __future__ import annotations
import hashlib
from pathlib import Path

# Each pin corresponds to a visually reviewed, RGB re-encoded PNG containing
# only IHDR, IDAT and IEND chunks. Any new screenshot requires fresh review.
# Chromium 156.0.8078.4; browser demo served over loopback HTTP, shared email renderer.
# Source commit 88dfa0a2a84efd6e1bf163d3b77c53f36a3bd4ef; Actions run 47494497413, artifact 15922215589.
# Provenance: docs/screenshots/provenance.json.
REVIEWED_SCREENSHOTS = {
    'docs/screenshots/availability-email.png': 'b708b93b45a80334bf4405cbf7d5ef6c87455c60d58257158556485a95661d7b',
    'docs/screenshots/recommendation-demo.png': 'de8d787b1d19e1c455217b2f83ac0fe0eb38d2706b0038f7c7f57d59d53ddfd2',
    'docs/screenshots/recommendation-email.png': 'a2a3a02d3cc7c3f73385ff9594de1fea1bd5bbabbe94ff0da9dc3cd16ec7773d',
    'docs/screenshots/recommendation-mobile.png': '09b078804ea1b794f06ffe0dbb7ae247b6b1382fb1b45e4a02f0895b00bbfaaa',
    'docs/screenshots/selection-explanation.png': '8386ac44216a92608069c09a4fcaa41b10d760617dad94a3163d0d79bce09dbf',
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
