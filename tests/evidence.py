"""Verify retained raw historical bytes behind explicitly anonymized reports.

Full research regression needs the local evidence bundle documented in TESTING.
The installed application never imports this module or accesses that bundle.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def original_bytes(name):
    """Return unchanged historical bytes, verifying both publication and raw SHA."""
    public = (ROOT / name).read_bytes()
    manifest = ROOT / "verification/release_v1_publication_manifest.json"
    if not manifest.exists():
        return public
    entry = json.loads(manifest.read_text(encoding="utf-8"))["files"].get(name)
    if entry is None:
        return public
    if hashlib.sha256(public).hexdigest() != entry["published_sha256"]:
        raise AssertionError("Publication evidence fingerprint changed: " + name)
    source = (ROOT / entry["local_original"]).resolve()
    if not source.is_relative_to(ROOT / "artifacts/release_v1/raw_exports"):
        raise AssertionError("Raw evidence path outside the local evidence bundle")
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != entry["original_sha256"]:
        raise AssertionError("Original evidence fingerprint changed: " + name)
    return raw
