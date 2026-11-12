"""Measure own streaming hashes against test-only hashlib, without extrapolated acceptance."""
import argparse
import cProfile
from datetime import datetime, timezone
import hashlib
import importlib
import io
import json
from pathlib import Path
import pstats
import sys
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--algorithm", required=True, choices=("sha256", "sha3-256"))
    parser.add_argument("--bytes", type=int, default=2 * 1024 * 1024)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()
    if args.bytes <= 0:
        parser.error("--bytes must be positive")
    module, name, oracle = (("sha256", "SHA256", hashlib.sha256) if args.algorithm == "sha256"
                            else ("sha3_256", "SHA3_256", hashlib.sha3_256))
    cls = getattr(importlib.import_module("cryptocore.hash." + module), name)
    chunk = bytes(range(256)) * 256
    warm = cls()
    warm.update(chunk)
    profile = cProfile.Profile() if args.profile else None
    if profile:
        profile.enable()
    value = cls()
    started = time.perf_counter()
    remaining = args.bytes
    while remaining:
        part = chunk[:min(len(chunk), remaining)]
        value.update(part)
        remaining -= len(part)
    got = value.hexdigest()
    elapsed = time.perf_counter() - started
    if profile:
        profile.disable()
        report = io.StringIO()
        pstats.Stats(profile, stream=report).strip_dirs().sort_stats("tottime").print_stats(15)
        args.report.with_suffix(".profile.txt").write_text(report.getvalue(), encoding="utf-8")
    expected = oracle()
    started = time.perf_counter()
    remaining = args.bytes
    while remaining:
        part = chunk[:min(len(chunk), remaining)]
        expected.update(part)
        remaining -= len(part)
    reference_seconds = time.perf_counter() - started
    assert got == expected.hexdigest()
    record = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "algorithm": args.algorithm,
              "bytes": args.bytes, "seconds": elapsed, "bytes_per_second": args.bytes / elapsed,
              "expected_gib_plus_one_seconds": ((1 << 30) + 1) * elapsed / args.bytes,
              "hashlib_seconds": reference_seconds, "digest": got, "matches_hashlib": True,
              "python": sys.version, "jit_enabled": getattr(sys._jit, "is_enabled", lambda: False)(),
              "profiled": args.profile,
              "implementation_sha256": hashlib.sha256(Path(sys.modules[cls.__module__].__file__).read_bytes()).hexdigest()}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2), flush=True)


if __name__ == "__main__":
    main()
