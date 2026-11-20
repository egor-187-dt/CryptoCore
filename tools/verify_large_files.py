"""Real, resumable-evidence large-file checks of the project's own hashes.

The file is reused across algorithms; each algorithm starts at byte zero.
No extrapolation is accepted as a completed check. Windows child processes
are put in memory-limited Job Objects before any input is read.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts" / "stage2"
VERIFY = ROOT / "verification"
INPUT = ARTIFACTS / "large_input.bin"
INPUT_META = VERIFY / "stage2_large_input.json"
CHUNK = 65536


def utc():
    return datetime.now(timezone.utc).isoformat()


def save(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def source_hashes():
    paths = sorted((ROOT / "src/cryptocore/hash").glob("*.py"))
    return {str(p.relative_to(ROOT)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in paths}


def prepare(size):
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    if INPUT.exists():
        if not INPUT_META.exists():
            raise RuntimeError("Existing large input lacks metadata; do not overwrite it automatically")
        record = json.loads(INPUT_META.read_text(encoding="utf-8"))
        if record["bytes"] != size or INPUT.stat().st_size != size:
            raise RuntimeError("Existing input size differs; choose an explicit new artifact location")
        return record
    free = shutil.disk_usage(ARTIFACTS).free
    if free < size + 256 * 1024 * 1024:
        raise RuntimeError(f"Insufficient disk space: {free} bytes free for {size} bytes")
    started = time.perf_counter()
    hashes = {"sha256": hashlib.sha256(), "sha3-256": hashlib.sha3_256()}
    block = bytes(range(256)) * 4096
    left = size
    # Exclusive creation: never truncate an existing file.
    with INPUT.open("xb") as stream:
        while left:
            part = block[:min(left, len(block))]
            stream.write(part)
            for value in hashes.values():
                value.update(part)
            left -= len(part)
        stream.flush()
        os.fsync(stream.fileno())
    record = {"timestamp_utc": utc(), "path": str(INPUT.relative_to(ROOT)).replace("\\", "/"),
              "bytes": size, "disk_free_before_bytes": free,
              "generation_seconds": time.perf_counter() - started,
              "generator": "bytes(range(256)) repeated, truncated to the requested length; streaming 1 MiB writes",
              "reference_digests": {key: value.hexdigest() for key, value in hashes.items()}}
    save(INPUT_META, record)
    print(json.dumps({"input_prepared": record}), flush=True)
    return record


def worker(args):
    # Parent assigns the Windows Job Object before releasing this handshake.
    if sys.stdin.readline().strip() != "GO":
        raise RuntimeError("Missing memory-limit handshake")
    denied = False
    try:
        excessive = bytearray(2 * args.memory_limit)
    except MemoryError:
        denied = True
    else:
        del excessive
    if not denied:
        raise RuntimeError("Over-limit allocation succeeded; memory restriction was not proven")
    if args.worker == "sha256":
        from cryptocore.hash import SHA256
        value, expected = SHA256(), hashlib.sha256()
    else:
        from cryptocore.hash import SHA3_256
        value, expected = SHA3_256(), hashlib.sha3_256()
    sources = source_hashes()
    timestamp = utc()
    started = time.perf_counter()
    count = 0
    next_progress = 16 * 1024 * 1024
    max_tail = 0
    with INPUT.open("rb") as stream:
        while data := stream.read(CHUNK):
            value.update(data)
            expected.update(data)
            count += len(data)
            max_tail = max(max_tail, len(value._buffer))
            if count >= next_progress:
                save(ARTIFACTS / f"progress_{args.worker}.json",
                     {"timestamp_utc": utc(), "bytes_processed": count,
                      "seconds": time.perf_counter() - started})
                next_progress += 16 * 1024 * 1024
    digest = value.hexdigest()
    elapsed = time.perf_counter() - started
    reference = expected.hexdigest()
    if source_hashes() != sources:
        raise RuntimeError("Hash source changed during the run")
    original = json.loads(INPUT_META.read_text(encoding="utf-8"))
    passed = (count == original["bytes"] and digest == reference == original["reference_digests"][args.worker])
    from windows_limits import memory_info
    memory = memory_info(SimpleNamespace(_handle=-1))
    record = {"started_utc": timestamp, "finished_utc": utc(), "algorithm": args.worker,
              "status": "PASSED" if passed else "FAILED", "bytes_processed": count,
              "seconds": elapsed, "bytes_per_second": count / elapsed,
              "chunk_size": CHUNK, "max_tail_bytes": max_tail,
              "digest": digest, "hashlib_digest": reference, "matches_hashlib": digest == reference,
              "input_sha256": original["reference_digests"]["sha256"],
              "over_limit_allocation_bytes": 2 * args.memory_limit, "over_limit_allocation_denied": denied,
              "process_memory_limit_bytes": args.memory_limit,
              "input_path": str(INPUT), "input_bytes": original["bytes"],
              "size_definition": "GB = 1000000000 bytes; m4 requires strictly more than 1 GB",
              "peak_working_set_bytes": memory["peak_working_set_bytes"],
              "peak_pagefile_bytes": memory["peak_pagefile_bytes"],
              "python": sys.version, "platform": platform.platform(), "source_sha256": sources}
    save(args.result, record)
    if not passed:
        raise RuntimeError("Large-file comparison failed")


def run(args):
    if os.name != "nt":
        raise RuntimeError("This evidence runner implements Windows Job Objects only")
    from windows_limits import MemoryJob, memory_info, prevent_sleep
    original = prepare(args.bytes)
    algorithms = args.algorithms
    if args.stop_file and args.stop_file.exists():
        raise RuntimeError("Stop file already exists; review it before starting another run")
    for algorithm in algorithms:
        report = VERIFY / f"stage2_large_{algorithm}.json"
        if report.exists():
            raise RuntimeError(f"{report.name} already exists; do not repeat an expensive check implicitly")
    plan = {"timestamp_utc": utc(), "status": "RUNNING", "algorithms": algorithms,
            "bytes": original["bytes"], "chunk_size": CHUNK,
            "process_memory_limit_bytes": args.memory_limit,
            "memory_scope": "Committed memory available to each worker process, limited by a Windows Job Object; not physical host RAM",
            "disk_free_bytes": shutil.disk_usage(ARTIFACTS).free,
            "source_sha256": source_hashes(), "benchmarks": {}}
    for algorithm in algorithms:
        name = "sha256" if algorithm == "sha256" else "sha3"
        benchmark = args.benchmark_report or VERIFY / f"stage2_{name}_after.json"
        record = json.loads(benchmark.read_text(encoding="utf-8"))
        if record["algorithm"] != algorithm:
            raise RuntimeError("Benchmark algorithm differs from selected worker")
        plan["benchmarks"][algorithm] = {"bytes": record["bytes"], "seconds": record["seconds"],
                                          "bytes_per_second": record["bytes_per_second"],
                                          "estimated_seconds": args.bytes / record["bytes_per_second"]}
    plan_path = args.execution_report or VERIFY / "stage2_large_hashes_execution.json"
    if plan_path.exists():
        raise RuntimeError("Execution report already exists; select a new --execution-report")
    save(plan_path, plan)
    print(json.dumps({"preflight": plan}), flush=True)
    children = []
    began = time.perf_counter()
    try:
        plan["sleep_prevention_result"] = prevent_sleep(True)
        save(plan_path, plan)
        for algorithm in algorithms:
            job = MemoryJob(args.memory_limit)
            result = ARTIFACTS / f"large_{algorithm}_worker.json"
            log = (ARTIFACTS / f"large_{algorithm}.log").open("w", encoding="utf-8")
            command = [sys.executable, str(Path(__file__).resolve()), "--worker", algorithm,
                       "--memory-limit", str(args.memory_limit), "--result", str(result),
                       "--work-dir", str(ARTIFACTS), "--metadata", str(INPUT_META)]
            process = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.PIPE, stdout=log, stderr=log, text=True)
            children.append({"algorithm": algorithm, "process": process, "job": job, "log": log,
                             "result": result, "command": command, "peak_working_set_bytes": 0})
            job.assign(process)
            if job.query()["process_memory_limit"] != args.memory_limit:
                raise RuntimeError("Windows returned an unexpected memory limit")
            process.stdin.write("GO\n")
            process.stdin.flush()
            process.stdin.close()
        active = True
        while active:
            active = False
            snapshot = []
            for child in children:
                process = child["process"]
                if process.poll() is None:
                    active = True
                    memory = memory_info(process)
                    child["peak_working_set_bytes"] = max(child["peak_working_set_bytes"], memory["peak_working_set_bytes"])
                progress_file = ARTIFACTS / f"progress_{child['algorithm']}.json"
                progress = json.loads(progress_file.read_text(encoding="utf-8")) if progress_file.exists() else {}
                snapshot.append({"algorithm": child["algorithm"], "exit_code": process.poll(), **progress})
                if process.poll() is not None and not child.get("collected"):
                    child["log"].close()
                    if process.returncode != 0 or not child["result"].exists():
                        raise RuntimeError(f"{child['algorithm']} failed with exit {process.returncode}; see {child['log'].name}")
                    report = json.loads(child["result"].read_text(encoding="utf-8"))
                    report.update({"windows_job": child["job"].query(),
                                   "peak_working_set_bytes": max(report["peak_working_set_bytes"], child["peak_working_set_bytes"]),
                                   "command": child["command"], "exit_code": process.returncode})
                    save(VERIFY / f"stage2_large_{child['algorithm']}.json", report)
                    child["collected"] = True
            print(json.dumps({"elapsed_seconds": time.perf_counter() - began, "workers": snapshot}), flush=True)
            if active:
                if args.stop_file and args.stop_file.exists():
                    raise InterruptedError("Stopped by explicit request through --stop-file")
                time.sleep(20)
        plan.update({"status": "PASSED", "finished_utc": utc(), "wall_seconds": time.perf_counter() - began})
    except BaseException as error:
        plan.update({"status": "INTERRUPTED" if isinstance(error, InterruptedError) else "FAILED",
                     "error": str(error), "finished_utc": utc(),
                     "wall_seconds": time.perf_counter() - began})
        raise
    finally:
        for child in children:
            if child["process"].poll() is None:
                child["process"].terminate()
                child["process"].wait()
            child["log"].close()
            child["job"].close()
        plan["sleep_prevention_released"] = prevent_sleep(False)
        save(plan_path, plan)


def main():
    global ARTIFACTS, INPUT, INPUT_META
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bytes", type=int, default=1000000001)
    parser.add_argument("--algorithms", nargs="+", choices=("sha256", "sha3-256"))
    parser.add_argument("--memory-limit", type=int, default=96 * 1024 * 1024)
    parser.add_argument("--worker", choices=("sha256", "sha3-256"))
    parser.add_argument("--result", type=Path)
    parser.add_argument("--work-dir", type=Path, default=ARTIFACTS)
    parser.add_argument("--metadata", type=Path, default=INPUT_META)
    parser.add_argument("--execution-report", type=Path)
    parser.add_argument("--benchmark-report", type=Path)
    parser.add_argument("--stop-file", type=Path)
    args = parser.parse_args()
    ARTIFACTS = args.work_dir.resolve()
    INPUT = ARTIFACTS / "large_input.bin"
    INPUT_META = args.metadata.resolve()
    if not ARTIFACTS.is_relative_to(ROOT / "artifacts"):
        parser.error("--work-dir must stay inside the project's artifacts directory")
    if args.worker:
        worker(args)
    else:
        if not args.algorithms or len(args.algorithms) != 1:
            parser.error("Select exactly one algorithm per invocation; run them sequentially")
        if args.bytes <= 1000000000:
            parser.error("Acceptance run must use more than 1 GB (1000000000 bytes)")
        if args.memory_limit < 48 * 1024 * 1024 or args.memory_limit >= args.bytes:
            parser.error("Memory limit must be >=48 MiB and smaller than the file")
        run(args)


if __name__ == "__main__":
    main()
