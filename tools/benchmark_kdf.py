"""Real own-PBKDF2 measurements in separate Windows processes (no time SLA).

Pilot first, then sequential 10k/100k/1M. Completed runs are never overwritten.
No former STS/hash/GCM/HMAC resource experiment is repeated by this script.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "artifacts/sprint7/benchmark"
PASSWORD = b"CryptoCore S7 public benchmark password"
SALT = bytes(range(16))
DKLEN = 32
REPORT_PREFIX = "sprint7_benchmark"


def utc(): return datetime.now(timezone.utc).isoformat()


def save(path, record):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2)
        stream.write("\n")


def sources():
    paths = [*sorted((ROOT / "src/cryptocore/kdf").glob("*.py")),
             ROOT / "src/cryptocore/mac/hmac.py", ROOT / "src/cryptocore/hash/sha256.py",
             ROOT / "src/cryptocore/hash/_sha256.py"]
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def worker(args):
    if sys.stdin.readline().strip() != "GO": raise RuntimeError("Worker gate not released")
    from cryptocore.kdf import pbkdf2_hmac_sha256
    from windows_limits import memory_info
    before = sources()
    began_utc, start = utc(), time.perf_counter()
    result = pbkdf2_hmac_sha256(PASSWORD, SALT, args.iterations, DKLEN)
    elapsed = time.perf_counter() - start
    if before != sources(): raise RuntimeError("KDF source changed during measurement")
    memory = memory_info(SimpleNamespace(_handle=-1))
    save(args.result, {"status": "COMPLETED", "started_utc": began_utc, "finished_utc": utc(),
                       "iterations": args.iterations, "dklen": DKLEN, "derived_key_hex": result.hex(),
                       "seconds": elapsed, "source_sha256": before, "python": sys.version,
                       "platform": platform.platform(), "processor": platform.processor(), **memory})


def run_case(count):
    from windows_limits import memory_info, prevent_sleep
    folder, output = WORK / str(count), ROOT / f"verification/{REPORT_PREFIX}_{count}.json"
    if folder.exists() or output.exists(): raise FileExistsError("Preserve measurement: " + str(count))
    folder.mkdir(parents=True)
    raw = folder / "worker.json"
    command = [sys.executable, "-B", str(Path(__file__).resolve()), "--worker", "--iterations", str(count), "--result", str(raw)]
    expected = hashlib.pbkdf2_hmac("sha256", PASSWORD, SALT, count, DKLEN).hex()
    record = {"created_utc": utc(), "status": "NOT_VERIFIED", "iterations": count, "dklen": DKLEN,
              "password_hex": PASSWORD.hex(), "salt_hex": SALT.hex(), "public_test_fixtures": True,
              "independent_hashlib_hex": expected, "command": command,
              "memory_scope": "Actual process peak working set/private commit; no invented acceptance limit"}
    process, started = None, time.perf_counter()
    try:
        record["sleep_guard_requested"] = prevent_sleep(True)
        with (folder / "worker.log").open("x", encoding="utf-8") as log:
            process = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.PIPE, stdout=log, stderr=log, text=True)
            process.stdin.write("GO\n"); process.stdin.close()
            progress_at = 0
            while process.poll() is None:
                if (WORK / "STOP").exists(): raise InterruptedError("STOP requested")
                elapsed = time.perf_counter() - started
                if elapsed >= progress_at:
                    print(json.dumps({"iterations": count, "elapsed_seconds": elapsed, "memory": memory_info(process)}), flush=True)
                    progress_at = elapsed + 20
                time.sleep(1)
        record["exit_code"] = process.returncode
        if process.returncode: raise RuntimeError("PBKDF2 worker failed; inspect worker.log")
        record.update(json.loads(raw.read_text()))
        record["matches_independent"] = record["derived_key_hex"] == expected
        record["status"] = "PASSED" if record["matches_independent"] else "FAILED"
        if record["status"] != "PASSED": raise RuntimeError("Independent PBKDF2 comparison failed")
    except BaseException as error:
        record.update(status="INTERRUPTED" if isinstance(error, (KeyboardInterrupt, InterruptedError)) else "FAILED", error=str(error))
        raise
    finally:
        if process is not None and process.poll() is None:
            process.terminate(); process.wait()
        record.update(coordinator_finished_utc=utc(), wall_seconds=time.perf_counter()-started,
                      sleep_guard_released=prevent_sleep(False))
        save(output, record)
    print(json.dumps({k: record[k] for k in ("status", "iterations", "seconds", "peak_working_set_bytes", "matches_independent")}), flush=True)
    return record


def main():
    global WORK, REPORT_PREFIX
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--pilot", action="store_true"); modes.add_argument("--full", action="store_true")
    modes.add_argument("--worker", action="store_true")
    parser.add_argument("--iterations", type=int); parser.add_argument("--result", type=Path)
    parser.add_argument("--run-id", help="New paths; ASCII letters, digits, underscore or dash (1..64)")
    args = parser.parse_args()
    if args.worker: return worker(args)
    if args.run_id:
        if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.run_id) is None:
            parser.error("Invalid run-id")
        WORK = WORK / args.run_id
        REPORT_PREFIX += "_" + args.run_id
    if (WORK / "STOP").exists(): parser.error("STOP exists; inspect it before starting")
    protocol = ROOT / f"verification/{REPORT_PREFIX}_protocol.json"
    if args.pilot:
        if protocol.exists(): raise FileExistsError("Preserve protocol")
        record = run_case(1000)
        save(protocol, {"created_utc": utc(), "pilot_status": record["status"], "pilot_iterations": 1000,
                        "pilot_seconds": record["seconds"], "dklen": DKLEN,
                        "password_hex": PASSWORD.hex(), "salt_hex": SALT.hex(),
                        "planned_iterations": [10000, 100000, 1000000],
                        "estimated_seconds": {str(c): record["seconds"]*c/1000 for c in (10000,100000,1000000)},
                        "acceptance_time_SLA": None, "no_iteration_dependent_U_history": True})
    else:
        plan = json.loads(protocol.read_text())
        if plan["pilot_status"] != "PASSED" or plan["dklen"] != 32: raise RuntimeError("Successful matching pilot required")
        summary = ROOT / f"verification/{REPORT_PREFIX}_summary.json"
        if summary.exists(): raise FileExistsError("Preserve completed measurements")
        records = []
        for count in plan["planned_iterations"]:
            path = ROOT / f"verification/{REPORT_PREFIX}_{count}.json"
            if path.exists():
                record = json.loads(path.read_text())
                if record["status"] != "PASSED" or record["source_sha256"] != sources():
                    raise RuntimeError("Existing measurement incomplete or source differs; inspect it")
                if record["password_hex"] != PASSWORD.hex() or record["salt_hex"] != SALT.hex() or record["dklen"] != DKLEN:
                    raise RuntimeError("Existing workload differs")
            else: record = run_case(count)
            records.append(record)
        save(summary, {"timestamp_utc": utc(), "status": "PASSED", "dklen": DKLEN,
                       "iterations": [r["iterations"] for r in records],
                       "measurements": [{k:r[k] for k in ("iterations", "seconds", "peak_working_set_bytes", "peak_pagefile_bytes", "matches_independent")} for r in records],
                       "scope": "Actual complete own-PBKDF2 runs; no extrapolation replaces 1M", "time_SLA": None})


if __name__ == "__main__": main()
