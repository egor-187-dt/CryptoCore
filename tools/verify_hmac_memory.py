"""Real HMAC file processing under a Windows committed-memory Job Object.

Run --pilot first, inspect its recorded estimate, then --full. Each run uses
its own paths and refuses to overwrite results. No previous hash/STS run is
started. A STOP file or Ctrl+C interrupts the worker without claiming success.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import hmac as reference
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "artifacts/sprint5_20261120/memory"
VERIFY = ROOT / "verification"
LIMIT = 64 * 1024 * 1024
FULL_BYTES = 96 * 1024 * 1024 + 1
KEY = b"\xaa" * 131  # Public RFC 4231 fixture, never a production secret.


def utc():
    return datetime.now(timezone.utc).isoformat()


def save(path, value):
    if path.exists():
        raise FileExistsError(f"Preserve existing evidence: {path}")
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def sources():
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((ROOT / "src/cryptocore").rglob("*.py"))}


def worker(args):
    if sys.stdin.readline().strip() != "GO":
        raise RuntimeError("Memory-limit gate not released")
    # The process is in its memory-limited Job before allocation/data access.
    from windows_limits import memory_info
    from cryptocore.digest_io import digest_input, publish_text
    from cryptocore.mac import HMAC
    before = sources()
    denied = False
    try:
        unexpected = bytearray(2 * LIMIT)
        del unexpected
    except MemoryError:
        denied = True
    if not denied:
        raise RuntimeError("Job Object did not deny the over-limit allocation")

    class CountedContext:
        def __init__(self):
            self.context = HMAC(KEY)
            self.bytes = self.chunks = self.max_chunk = self.max_tail = 0

        def update(self, data):
            self.bytes += len(data)
            self.chunks += 1
            self.max_chunk = max(self.max_chunk, len(data))
            self.context.update(data)
            self.max_tail = max(self.max_tail, len(self.context._inner._buffer))

        def digest(self):
            return self.context.digest()

    context = CountedContext()
    began_utc, began = utc(), time.perf_counter()
    tag = digest_input(str(args.data), context)
    elapsed = time.perf_counter() - began
    publish_text(str(args.output), f"{tag.hex()} {args.data}\n")
    assert context.context.verify(tag)
    assert not context.context.verify(bytes([tag[0] ^ 1]) + tag[1:])
    if sources() != before:
        raise RuntimeError("Source changed during HMAC run")
    memory = memory_info(SimpleNamespace(_handle=-1))
    save(args.result, {"started_utc": began_utc, "finished_utc": utc(), "status": "COMPLETED",
                      "bytes_processed": context.bytes, "seconds": elapsed,
                      "bytes_per_second": context.bytes / elapsed,
                      "hmac_sha256": tag.hex(), "read_calls": context.chunks,
                      "max_chunk_bytes": context.max_chunk, "max_tail_bytes": context.max_tail,
                      "process_memory_limit_bytes": LIMIT, "over_limit_allocation_bytes": 2 * LIMIT,
                      "over_limit_allocation_denied": denied, "source_sha256": before,
                      "peak_working_set_bytes": memory["peak_working_set_bytes"],
                      "peak_pagefile_bytes": memory["peak_pagefile_bytes"],
                      "api": "CryptoCore HMAC + shared digest_input/publish_text; full read, no library MAC computation",
                      "key": "public RFC 4231 case 6/7 key: 131 bytes 0xaa",
                      "python": sys.version})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--pilot", action="store_true")
    modes.add_argument("--full", action="store_true")
    modes.add_argument("--worker", action="store_true")
    parser.add_argument("--data", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--result", type=Path)
    args = parser.parse_args()
    if args.worker:
        return worker(args)
    from windows_limits import MemoryJob, memory_info, prevent_sleep
    phase = "pilot" if args.pilot else "full"
    goal = 1024 * 1024 if args.pilot else FULL_BYTES
    result_path = VERIFY / ("sprint5_memory_pilot.json" if args.pilot else "sprint5_memory.json")
    protocol_path = VERIFY / "sprint5_memory_protocol.json"
    stop = WORK / "STOP"
    folder = WORK / phase
    if result_path.exists() or folder.exists() or stop.exists():
        parser.error("Run/result/STOP exists; preserve it and inspect before continuing")
    if args.full:
        plan = json.loads(protocol_path.read_text())
        if plan["pilot_status"] != "PASSED" or plan["full_bytes"] != goal or plan["process_memory_limit_bytes"] != LIMIT:
            parser.error("A successful matching pilot protocol is required")
    folder.mkdir(parents=True)
    data, output, raw_result = folder / "input.bin", folder / "result.mac", folder / "worker.json"
    disk_free = shutil.disk_usage(folder).free
    if disk_free < goal + 32 * 1024 * 1024:
        raise RuntimeError("Insufficient disk space")
    oracle, sha = reference.new(KEY, digestmod="sha256"), hashlib.sha256()
    block = bytes(range(256)) * 4096
    remaining = goal
    with data.open("xb") as target:
        while remaining:
            piece = block[:min(len(block), remaining)]
            target.write(piece)
            oracle.update(piece)
            sha.update(piece)
            remaining -= len(piece)
    command = [sys.executable, str(Path(__file__).resolve()), "--worker", "--data", str(data),
               "--output", str(output), "--result", str(raw_result)]
    record = {"started_utc": utc(), "phase": phase, "status": "NOT_VERIFIED", "input_bytes": goal,
              "file_path": str(data.relative_to(ROOT)), "file_sha256": sha.hexdigest(),
              "independent_hmac_sha256": oracle.hexdigest(), "key_hex": KEY.hex(),
              "generator": "bytes(range(256)) repeated; streaming 1 MiB writes",
              "disk_free_before_bytes": disk_free, "command": command,
              "report_scope": "full HMAC computation under per-process memory limit, not machine physical RAM"}
    process = None
    job = MemoryJob(LIMIT)
    began = time.perf_counter()
    try:
        record["sleep_guard_requested"] = prevent_sleep(True)
        with (folder / "worker.log").open("w", encoding="utf-8") as log:
            process = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.PIPE,
                                       stdout=log, stderr=log, text=True)
            job.assign(process)
            process.stdin.write("GO\n")
            process.stdin.close()
            next_progress = 0
            while process.poll() is None:
                if stop.exists():
                    raise InterruptedError("Explicit STOP file")
                elapsed = time.perf_counter() - began
                if elapsed >= next_progress:
                    print(json.dumps({"phase": phase, "elapsed_seconds": elapsed,
                                      "memory": memory_info(process)}), flush=True)
                    next_progress = elapsed + 20
                time.sleep(1)
        record["exit_code"] = process.returncode
        if process.returncode:
            raise RuntimeError(f"Worker exited {process.returncode}; see {folder / 'worker.log'}")
        actual = json.loads(raw_result.read_text())
        record.update(actual)
        record["windows_job"] = job.query()
        record["matches_independent_hmac"] = actual["hmac_sha256"] == oracle.hexdigest()
        passed = (actual["bytes_processed"] == goal and record["matches_independent_hmac"]
                  and actual["over_limit_allocation_denied"] and actual["max_chunk_bytes"] <= 65536
                  and actual["max_tail_bytes"] < 64 and actual["peak_working_set_bytes"] <= LIMIT
                  and record["windows_job"]["peak_process_commit_bytes"] <= LIMIT)
        record["status"] = "PASSED" if passed else "FAILED"
        if not passed:
            raise RuntimeError("HMAC result or memory criteria failed")
    except BaseException as error:
        record.update(status="INTERRUPTED" if isinstance(error, (KeyboardInterrupt, InterruptedError)) else "FAILED",
                      error=str(error))
        raise
    finally:
        # Closing the job kills an interrupted worker; successful results stay.
        job.close()
        if process is not None and process.poll() is None:
            process.wait()
        record.update(coordinator_finished_utc=utc(), wall_seconds=time.perf_counter() - began,
                      sleep_guard_released=prevent_sleep(False))
        save(result_path, record)
    if args.pilot:
        save(protocol_path, {"created_utc": utc(), "pilot_status": record["status"],
                             "pilot_report": str(result_path.relative_to(ROOT)),
                             "pilot_bytes": goal, "pilot_seconds": record["seconds"],
                             "pilot_peak_working_set_bytes": record["peak_working_set_bytes"],
                             "full_bytes": FULL_BYTES, "process_memory_limit_bytes": LIMIT,
                             "estimated_full_seconds": FULL_BYTES / record["bytes_per_second"],
                             "input_larger_than_available_process_memory": FULL_BYTES > LIMIT,
                             "old_hash_and_STS_runs_repeated": False})
    print(json.dumps({key: record[key] for key in ("status", "phase", "input_bytes", "seconds",
                      "peak_working_set_bytes", "hmac_sha256", "matches_independent_hmac")}), flush=True)


if __name__ == "__main__":
    main()
