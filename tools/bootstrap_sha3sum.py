"""Obtain only the authorized portable Perl runtime and original sha3sum.

No installer, compiler, registry changes, PATH changes or package installation.
Archive authenticity is checked against the publisher's HTTPS release manifest.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "artifacts/sprint4_completion_20261112/sha3sum"
VERSION = "5.42.3.1"
EXPECTED = "6a081a811781c30aca51dbc036afd93092af91e3297901f02c17043795a10690"
MANIFEST = "https://strawberryperl.com/releases.json"


def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "CryptoCore-verification/1"}), timeout=60)


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    with fetch(MANIFEST) as response:
        raw = response.read()
    (DEST / "official_releases.json").write_bytes(raw)
    release = next(r for r in json.loads(raw) if r["version"] == VERSION)
    package = release["edition"]["portable"]
    if package["sha256"] != EXPECTED or not package["url"].startswith(
            "https://github.com/StrawberryPerl/Perl-Dist-Strawberry/releases/download/"):
        raise RuntimeError("Official manifest differs from the explicitly approved version/checksum")
    archive = DEST / Path(package["url"]).name
    if not archive.exists():
        with fetch(package["url"]) as incoming, archive.open("xb") as outgoing:
            shutil.copyfileobj(incoming, outgoing, 1024 * 1024)
    with archive.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if archive.stat().st_size != package["size"] or actual != EXPECTED:
        raise RuntimeError("Portable archive size/SHA-256 verification failed; extraction not performed")
    with zipfile.ZipFile(archive) as source:
        all_names = source.namelist()
        (DEST / "archive_members.json").write_text(json.dumps(all_names, indent=2), encoding="utf-8")
        # Core modules are required by the unmodified Perl interpreter/script.
        # Only the Digest::SHA3 module is taken from the optional site modules.
        selected = [name for name in all_names if not name.endswith("/") and (
            name.startswith("perl/lib/") or
            name in ("perl/bin/perl.exe", "perl/bin/perl542.dll") or
            (name.startswith("perl/bin/") and name.lower().endswith(".dll")) or
            name.startswith("perl/site/lib/auto/Digest/SHA3/") or
            name.startswith("perl/vendor/lib/auto/Digest/SHA3/") or
            name == "perl/site/lib/Digest/SHA3.pm" or
            name == "perl/vendor/lib/Digest/SHA3.pm" or
            name in ("perl/site/bin/sha3sum", "perl/site/bin/sha3sum.bat", "perl/bin/sha3sum", "perl/bin/sha3sum.bat"))]
        hashes = {}
        for name in selected:
            target = (DEST / name).resolve()
            if not target.is_relative_to(DEST.resolve()):
                raise RuntimeError("Archive path escapes the project artifact directory")
            data = source.read(name)
            if target.exists() and target.read_bytes() != data:
                raise RuntimeError("Existing extracted runtime differs; refusing to overwrite")
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                target.write_bytes(data)
            hashes[name] = hashlib.sha256(data).hexdigest()
    record = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "version": VERSION,
              "manifest_url": MANIFEST, "archive_url": package["url"],
              "official_sha256": EXPECTED, "actual_sha256": actual,
              "archive_bytes": archive.stat().st_size, "extracted_files": hashes,
              "extract_root": DEST.relative_to(ROOT).as_posix(),
              "system_installation": False, "path_modified": False, "compilers_extracted": False}
    (ROOT / "verification/sprint4_sha3sum_toolchain.json").write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k:v for k,v in record.items() if k != "extracted_files"}, indent=2), flush=True)
    print("Extracted", len(hashes), "files; executable/script candidates:",
          [p for p in hashes if p.endswith(("perl.exe", "SHA3.pm", "sha3sum", "sha3sum.bat"))], flush=True)


if __name__ == "__main__":
    main()
