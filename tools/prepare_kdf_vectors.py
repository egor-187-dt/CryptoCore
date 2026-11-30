"""Extract both PBKDF2-HMAC-SHA256 vectors from official RFC7914 section11."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
URL = "https://www.rfc-editor.org/rfc/rfc7914.txt"


def main():
    output = ROOT / "tests/vectors/rfc7914_pbkdf2_sha256.json"
    metadata = ROOT / "verification/sprint7_vectors.json"
    if output.exists() or metadata.exists():
        raise FileExistsError("Preserve existing RFC7914 fixtures/provenance")
    request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    raw = urllib.request.urlopen(request, timeout=120).read()
    folder = ROOT / "artifacts/sprint7/vectors"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "rfc7914.txt").open("xb") as stream: stream.write(raw)
    pattern = r'PBKDF2-HMAC-SHA-256 \(P="([^"]*)", S="([^"]*)",\s*c=(\d+), dkLen=(\d+)\) =\s*((?:[0-9a-f]{2}\s+){63}[0-9a-f]{2})'
    vectors = []
    for password, salt, count, length, expected in re.findall(pattern, raw.decode("ascii")):
        vectors.append({"password_hex": password.encode("ascii").hex(), "salt_hex": salt.encode("ascii").hex(),
                        "iterations": int(count), "dklen": int(length), "expected_hex": bytes.fromhex(expected).hex()})
    if len(vectors) != 2 or [v["iterations"] for v in vectors] != [1, 80000] or any(v["dklen"] != 64 for v in vectors):
        raise RuntimeError("Official section11 vectors could not be parsed exactly")
    record = {"url": URL, "section": 11, "algorithm": "PBKDF2-HMAC-SHA256",
              "source_bytes": len(raw), "source_sha256": hashlib.sha256(raw).hexdigest(), "vectors": vectors}
    with output.open("x", encoding="utf-8") as stream: json.dump(record, stream, indent=2); stream.write("\n")
    provenance = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "url": URL, "section": 11,
                  "source_sha256": record["source_sha256"], "fixture": output.relative_to(ROOT).as_posix(),
                  "fixture_sha256": hashlib.sha256(output.read_bytes()).hexdigest(), "vectors": 2,
                  "C19": "Explicit user clarification: RFC7914 SHA256 replaces incompatible RFC6070 SHA1 expectations; original requirements unchanged; S8-TEST-2 must retain this note"}
    with metadata.open("x", encoding="utf-8") as stream: json.dump(provenance, stream, indent=2); stream.write("\n")
    print(json.dumps(provenance))


if __name__ == "__main__": main()
