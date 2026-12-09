"""Check actual staged bytes, path privacy and preservation without publishing.

Run from the existing research workspace. The report describes the index at its
measurement time; adding the report itself necessarily creates another tree.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

from publish_evidence import normalize

ROOT = Path(__file__).resolve().parents[1]


def index_files():
    entries = subprocess.check_output(["git", "ls-files", "--stage", "-z"], cwd=ROOT)
    objects = []
    for row in entries.split(b"\0"):
        if not row:
            continue
        metadata, name = row.split(b"\t", 1)
        mode, oid, stage = metadata.split()
        if stage != b"0":
            raise RuntimeError("Unmerged index")
        objects.append((name.decode("utf-8"), oid.decode("ascii")))
    data = subprocess.check_output(["git", "cat-file", "--batch"], cwd=ROOT,
                                   input=("\n".join(oid for name, oid in objects) + "\n").encode("ascii"))
    offset = 0
    for name, oid in objects:
        end = data.index(b"\n", offset)
        header = data[offset:end].split()
        if header[1] != b"blob":
            raise RuntimeError("Non-file publication entry")
        size = int(header[2])
        yield name, oid, data[end + 1:end + 1 + size]
        offset = end + size + 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if args.report.exists():
        raise FileExistsError("Preserve prior index report")
    patterns = [r"gh[pousr]_[A-Za-z0-9]{30,}", r"github_pat_[A-Za-z0-9_]{20,}",
                r"AKIA[0-9A-Z]{16}", r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
                r"sk-(?:proj-)?[A-Za-z0-9_-]{35,}"]
    files = {}; differences = []; private = []; credentials = []; unwanted = []
    for name, oid, blob in index_files():
        current = (ROOT / name).read_bytes()
        if blob != current:
            differences.append({"path": name, "staged_sha256": hashlib.sha256(blob).hexdigest(),
                                "working_sha256": hashlib.sha256(current).hexdigest(),
                                "only_crlf": blob.replace(b"\r\n", b"\n") == current.replace(b"\r\n", b"\n")})
        text = blob.decode("utf-8-sig")
        if normalize(text) != text:
            private.append(name)
        if any(re.search(pattern, text) for pattern in patterns):
            credentials.append(name)
        path = Path(name)
        if any(part.lower() in {"artifacts", ".venv", "build", "dist", "__pycache__"} for part in path.parts) or path.suffix.lower() in {".whl", ".exe", ".dll", ".pyc", ".bin", ".zip"}:
            unwanted.append(name)
        files[name] = {"git_blob": oid, "sha256": hashlib.sha256(blob).hexdigest(), "bytes": len(blob)}
    base = json.loads((ROOT / "verification/sprint8_baseline.json").read_text(encoding="utf-8"))
    legacy = base["untracked"]
    preserved = all(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == base["sha256"][name] for name in legacy)
    subprocess.run(["git", "diff", "--cached", "--check"], cwd=ROOT, check=True)
    record = {"timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "status": "PASSED" if not (differences or private or credentials or unwanted) and preserved and not set(legacy) & files.keys() else "FAILED",
              "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip(),
              "index_tree": subprocess.check_output(["git", "write-tree"], cwd=ROOT).decode().strip(),
              "files": files, "file_count": len(files), "byte_mismatches": differences,
              "private_user_path_files": private, "credential_signature_files": credentials,
              "unwanted_files": unwanted, "legacy_68_preserved": preserved,
              "scope": "Exact current index vs working bytes; pattern scan plus manual review. Not a guarantee of detecting every possible secret."}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2); stream.write("\n")
    print(json.dumps({key: record[key] for key in ("status", "index_tree", "file_count", "byte_mismatches", "private_user_path_files", "unwanted_files", "legacy_68_preserved")}))
    return 0 if record["status"] == "PASSED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
