"""Supplement fixed dkLen32 acceptance measurements with real block-cost cases.

Run after the full regression, never concurrently with it. Public fixtures only.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import time
from types import SimpleNamespace

from benchmark_kdf import PASSWORD, SALT, sources
from windows_limits import memory_info, prevent_sleep

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", type=int, choices=(16, 33, 64))
    args = parser.parse_args()
    if args.worker is not None:
        from cryptocore.kdf import pbkdf2_hmac_sha256
        before = sources(); start = time.perf_counter()
        key = pbkdf2_hmac_sha256(PASSWORD, SALT, 10000, args.worker)
        seconds = time.perf_counter() - start
        if before != sources(): raise RuntimeError("KDF source changed")
        print(json.dumps({"iterations": 10000, "dklen": args.worker, "seconds": seconds,
                          "derived_key_hex": key.hex(), "source_sha256": before,
                          "python": sys.version, "platform": platform.platform(), "processor": platform.processor(),
                          **memory_info(SimpleNamespace(_handle=-1))}))
        return
    path = ROOT / "verification/sprint7_benchmark_lengths.json"
    if path.exists(): raise FileExistsError("Preserve existing length measurements")
    record = {"started_utc": datetime.now(timezone.utc).isoformat(), "status": "FAILED", "measurements": [],
              "password_hex": PASSWORD.hex(), "salt_hex": SALT.hex(), "public_test_fixtures": True,
              "scope": "Supplemental 10k calculations at dkLen16/33/64; core 10k/100k/1M comparison remains dkLen32"}
    try:
        record["sleep_guard_requested"] = prevent_sleep(True)
        for length in (16, 33, 64):
            command = [sys.executable, "-B", str(Path(__file__).resolve()), "--worker", str(length)]
            result = subprocess.run(command, cwd=ROOT, capture_output=True)
            if result.returncode: raise RuntimeError(result.stderr.decode("utf-8", "replace"))
            measurement = json.loads(result.stdout)
            expected = hashlib.pbkdf2_hmac("sha256", PASSWORD, SALT, 10000, length).hex()
            measurement.update(command=command, exit_code=result.returncode, independent_hashlib_hex=expected,
                               matches_independent=measurement["derived_key_hex"] == expected)
            record["measurements"].append(measurement)
            if not measurement["matches_independent"]: raise RuntimeError("Independent length comparison failed")
            print(json.dumps({k:measurement[k] for k in ("dklen", "seconds", "peak_working_set_bytes", "matches_independent")}), flush=True)
        record["status"] = "PASSED"
    finally:
        record["sleep_guard_released"] = prevent_sleep(False)
        record["finished_utc"] = datetime.now(timezone.utc).isoformat()
        with path.open("x", encoding="utf-8") as stream: json.dump(record, stream, indent=2); stream.write("\n")


if __name__ == "__main__": main()
