"""Extract all seven SHA-256 cases directly from the official RFC 4231 text."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def extract(text):
    """Parse the RFC's hex fields; expected tags are never computed locally."""
    sections = list(re.finditer(r"^4\.(\d)\.\s+Test Case (\d)\s*$", text, re.M))
    if [int(m.group(2)) for m in sections] != list(range(1, 8)):
        raise ValueError("Unexpected official RFC section layout")
    cases = []
    for index, start in enumerate(sections):
        part = text[start.end():sections[index + 1].start() if index < 6 else text.index("5.  Security Considerations", start.end())]
        lines = part.splitlines()

        def field(label):
            for pos, line in enumerate(lines):
                found = re.match(r"^   " + re.escape(label) + r"\s*=?\s*([0-9a-f]+)", line)
                if found:
                    chunks = [found.group(1)]
                    for extra in lines[pos + 1:]:
                        continuation = re.match(r"^ {18}([0-9a-f]+)(?:\s|$)", extra)
                        if continuation is None:
                            break
                        chunks.append(continuation.group(1))
                    return bytes.fromhex("".join(chunks)).hex()
            raise ValueError("Missing official hex field: " + label)

        key, data, expected = field("Key"), field("Data"), field("HMAC-SHA-256")
        case = int(start.group(2))
        if len(expected) != (32 if case == 5 else 64):
            raise ValueError("Unexpected RFC tag length")
        cases.append({"case": case, "section": "4." + start.group(1),
                      "key_hex": key, "data_hex": data, "expected_hex": expected,
                      "expected_bytes": len(expected) // 2,
                      "comparison": "128-bit prefix only" if case == 5 else "full 256-bit tag"})
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "tests/vectors/rfc4231_hmac_sha256.json")
    parser.add_argument("--source-dir", type=Path, default=ROOT / "artifacts/sprint5_20261120")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Fixture exists; choose another --output to preserve it")
    args.source_dir.mkdir(parents=True, exist_ok=True)
    sources = {}
    for number in (2104, 4231):
        url = f"https://www.rfc-editor.org/rfc/rfc{number}.txt"
        data = urllib.request.urlopen(url, timeout=60).read()
        cached = args.source_dir / f"rfc{number}.txt"
        if cached.exists() and cached.read_bytes() != data:
            raise ValueError("Existing official source differs; preserve it and investigate")
        if not cached.exists():
            cached.write_bytes(data)
        sources[str(number)] = {"url": url, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
        if number == 4231:
            cases = extract(data.decode("ascii"))
    record = {"retrieved_utc": datetime.now(timezone.utc).isoformat(), "sources": sources,
              "scope": "RFC 4231 SHA-256 cases 1-7; case 5 specifies only a 128-bit prefix, not a full tag",
              "cases": cases}
    args.output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "cases": len(cases), "sources": sources}, indent=2))


if __name__ == "__main__":
    main()
