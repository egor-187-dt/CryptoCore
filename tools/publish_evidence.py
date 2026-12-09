"""Preserve raw evidence and export path-only anonymized publication copies.

Input is an explicitly reviewed JSON list of project-relative files. No numbers,
booleans, test results, timings or checksums in the measured records are edited.
The separate manifest distinguishes raw and publication SHA-256 values.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "verification/release_v1_publication_manifest.json"
PROFILE = re.compile(r'(?i)(?:[A-Z]:[\\/]+Users[\\/]+[^\\/\s"<>]+|/(?:home|Users)/[^/\s"<>]+)')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def normalize(value):
    """Project paths are root-relative; non-project profile paths are neutral."""
    root = str(ROOT.resolve())
    variants = {root, root.replace("\\", "/"), root.replace("\\", "\\\\")}
    for prefix in sorted(variants, key=len, reverse=True):
        for separator in ("\\\\", "\\", "/"):
            value = value.replace(prefix + separator, "")
        value = value.replace(prefix, ".")
    return PROFILE.sub("<USER_PROFILE>", value)


def anonymize(value, locations, pointer=""):
    if isinstance(value, str):
        result = normalize(value)
        if result != value:
            locations.append({"location": pointer or "/", "purpose": "Project-root-relative paths or neutral historical profile paths"})
        return result
    if isinstance(value, list):
        return [anonymize(item, locations, pointer + "/" + str(i)) for i, item in enumerate(value)]
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            new_key = normalize(key)
            if new_key != key:
                locations.append({"location": pointer + "/<path-key>", "purpose": "Anonymized path key"})
            if new_key in result:
                raise ValueError("Path normalization would merge keys")
            result[new_key] = anonymize(item, locations, pointer + "/" + new_key)
        return result
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--files-from", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    names = json.loads(args.files_from.read_text(encoding="utf-8-sig"))
    record = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {
        "format": 1, "policy": "Only path-bearing strings anonymized; all measured values unchanged. Raw and published hashes are distinct.", "files": {}}
    changed = []
    for name in names:
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts or any(p.lower() in {"artifacts", ".venv", "build", "dist", "__pycache__"} for p in relative.parts):
            raise ValueError("Not a publication path")
        path = ROOT / relative
        if not path.is_file():
            raise FileNotFoundError(name)
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeError:
            continue
        if normalize(text) == text:
            continue
        if args.check:
            changed.append(name)
            continue
        locations = []
        if path.suffix == ".json":
            original = json.loads(text)
            public = anonymize(original, locations)
            output = (json.dumps(public, ensure_ascii=True, indent=2) + "\n").encode("utf-8")
        else:
            output = normalize(text).encode("utf-8")
            locations = [{"location": "line:" + str(i), "purpose": "Neutral historical journal/profile path"}
                         for i, line in enumerate(text.splitlines(), 1) if normalize(line) != line]
        raw_hash = digest(raw)
        backup = ROOT / "artifacts/release_v1/raw_exports" / raw_hash / relative
        backup.parent.mkdir(parents=True, exist_ok=True)
        if backup.exists():
            if backup.read_bytes() != raw:
                raise RuntimeError("Raw evidence backup collision")
        else:
            with backup.open("xb") as stream:
                stream.write(raw)
        if digest(backup.read_bytes()) != raw_hash:
            raise RuntimeError("Raw evidence backup failed")
        if name in record["files"]:
            raise RuntimeError("Publication copy changed after export: " + name)
        record["files"][name] = {"original_sha256": raw_hash, "published_sha256": digest(output),
                                 "original_bytes": len(raw), "published_bytes": len(output),
                                 "local_original": backup.relative_to(ROOT).as_posix(), "path_locations": locations}
        path.write_bytes(output)
        changed.append(name)
    if not args.check:
        record["updated_utc"] = datetime.now(timezone.utc).isoformat()
        MANIFEST.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"mode": "check" if args.check else "export", "files": changed, "count": len(changed)}))
    return 1 if args.check and changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
