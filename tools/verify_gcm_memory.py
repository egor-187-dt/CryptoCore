"""Actual streamed AAD > process memory, own GCM, independent OpenSSL EVP.

Run --pilot, inspect protocol, then --full. Existing evidence is never replaced.
The Windows Job limit is assigned before the worker's GO gate is released.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
WORK = ROOT / "artifacts/sprint6/memory"
LIMIT = 64 * 1024 * 1024
FULL = 96 * 1024 * 1024 + 1
CHUNK = 65536
KEY, NONCE, MESSAGE = bytes(range(16)), bytes(range(12)), bytes(range(256)) + b"x"


def utc():
    return datetime.now(timezone.utc).isoformat()


def save(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")


def sources():
    names = ("src/cryptocore/aes.py", "src/cryptocore/aead/__init__.py", "src/cryptocore/modes/gcm.py")
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in names}


def worker(args):
    if sys.stdin.readline().strip() != "GO":
        raise RuntimeError("Memory limit gate not released")
    from windows_limits import memory_info
    from cryptocore.modes.gcm import GCMEncryptor, GCMDecryptor
    denied = False
    try:
        oversized = bytearray(2 * LIMIT)
        del oversized
    except MemoryError:
        denied = True
    if not denied:
        raise RuntimeError("Memory enforcement failed")
    before = sources()
    phases = []
    ciphertext = tag = b""
    started = time.perf_counter()
    for phase in ("encrypt", "decrypt"):
        context = GCMEncryptor(KEY, NONCE) if phase == "encrypt" else GCMDecryptor(KEY, NONCE)
        processed = reads = max_chunk = max_tail = 0
        phase_started = time.perf_counter()
        try:
            with args.data.open("rb") as stream:
                while chunk := stream.read(CHUNK):
                    context.update_aad(chunk)
                    processed += len(chunk); reads += 1
                    max_chunk = max(max_chunk, len(chunk))
                    max_tail = max(max_tail, len(context._auth._hash.tail))
            if phase == "encrypt":
                ciphertext = context.update(MESSAGE)
                tag = context.finalize()
            else:
                context.update(ciphertext)
                context.finalize(tag)
                plaintext = []
                while chunk := context.read(): plaintext.append(chunk)
                if b"".join(plaintext) != MESSAGE:
                    raise RuntimeError("Decryption mismatch")
        finally:
            if phase == "decrypt": context.close()
        phases.append({"phase": phase, "aad_bytes_processed": processed, "read_calls": reads,
                       "max_chunk_bytes": max_chunk, "max_tail_bytes": max_tail,
                       "seconds": time.perf_counter() - phase_started})
    if before != sources():
        raise RuntimeError("GCM source changed during measurement")
    memory = memory_info(SimpleNamespace(_handle=-1))
    save(args.result, {"status": "COMPLETED", "phases": phases, "seconds": time.perf_counter() - started,
                       "ciphertext": ciphertext.hex(), "tag": tag.hex(), "source_sha256": before,
                       "over_limit_allocation_denied": denied, "over_limit_allocation_bytes": 2 * LIMIT, **memory})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--pilot", action="store_true"); modes.add_argument("--full", action="store_true")
    modes.add_argument("--worker", action="store_true")
    parser.add_argument("--data", type=Path); parser.add_argument("--result", type=Path)
    args = parser.parse_args()
    if args.worker: return worker(args)
    from windows_limits import MemoryJob, memory_info, prevent_sleep
    from tests.openssl_evp import EVP
    phase, goal = ("pilot", 1024 * 1024) if args.pilot else ("full", FULL)
    folder = WORK / phase
    output = ROOT / f"verification/sprint6_memory_{phase}.json"
    protocol = ROOT / "verification/sprint6_memory_protocol.json"
    if folder.exists() or output.exists() or (WORK / "STOP").exists():
        parser.error("Preserve existing run/evidence/STOP")
    if args.full:
        plan = json.loads(protocol.read_text())
        if plan["pilot_status"] != "PASSED" or plan["full_aad_bytes"] != FULL or plan["limit"] != LIMIT:
            parser.error("Matching successful pilot required")
    folder.mkdir(parents=True)
    free = shutil.disk_usage(folder).free
    if free < goal + 64 * 1024 * 1024: raise RuntimeError("Insufficient disk space")
    data, raw = folder / "aad.bin", folder / "worker.json"
    sha, oracle = hashlib.sha256(), EVP()
    with oracle.context(KEY, NONCE) as reference, data.open("xb") as stream:
        block = bytes(range(256)) * 256
        remaining = goal
        while remaining:
            piece = block[:min(len(block), remaining)]
            stream.write(piece); reference.aad(piece); sha.update(piece); remaining -= len(piece)
        expected_ciphertext, expected_tag = reference.update(MESSAGE), reference.finish()
    record = {"started_utc": utc(), "status": "NOT_VERIFIED", "phase": phase,
              "aad_bytes": goal, "chunk_bytes": CHUNK, "process_memory_limit_bytes": LIMIT,
              "data": str(data.relative_to(ROOT)), "data_sha256": sha.hexdigest(),
              "generator": "bytes(range(256)) repeated; real file, 65536-byte writes/reads",
              "key_hex": KEY.hex(), "nonce_hex": NONCE.hex(), "plaintext_hex": MESSAGE.hex(),
              "independent_tag": expected_tag.hex(), "independent_ciphertext": expected_ciphertext.hex(),
              "openssl_evp": oracle.provenance(), "disk_free_before_bytes": free,
              "scope": "streaming API AAD, encrypt AND decrypt; not CLI hex argv; per-process commit limit"}
    command = [sys.executable, str(Path(__file__).resolve()), "--worker", "--data", str(data), "--result", str(raw)]
    record["command"] = command
    job, process, began = MemoryJob(LIMIT), None, time.perf_counter()
    try:
        record["sleep_guard_requested"] = prevent_sleep(True)
        with (folder / "worker.log").open("x", encoding="utf-8") as log:
            process = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.PIPE, stdout=log, stderr=log, text=True)
            job.assign(process)
            process.stdin.write("GO\n"); process.stdin.close()
            next_progress = 0
            while process.poll() is None:
                if (WORK / "STOP").exists(): raise InterruptedError("STOP requested")
                elapsed = time.perf_counter() - began
                if elapsed >= next_progress:
                    print(json.dumps({"phase": phase, "seconds": elapsed, "memory": memory_info(process)}), flush=True)
                    next_progress = elapsed + 20
                time.sleep(1)
        record["exit_code"] = process.returncode
        if process.returncode: raise RuntimeError("Worker failed; inspect worker.log")
        record.update(json.loads(raw.read_text()))
        record["windows_job"] = job.query()
        record["matches_independent"] = (record["tag"] == expected_tag.hex() and record["ciphertext"] == expected_ciphertext.hex())
        passed = (record["matches_independent"] and record["over_limit_allocation_denied"]
                  and all(p["aad_bytes_processed"] == goal and p["max_chunk_bytes"] <= CHUNK and p["max_tail_bytes"] < 16 for p in record["phases"])
                  and record["peak_working_set_bytes"] <= LIMIT and record["windows_job"]["peak_process_commit_bytes"] <= LIMIT)
        record["status"] = "PASSED" if passed else "FAILED"
        if not passed: raise RuntimeError("GCM resource criteria failed")
    except BaseException as error:
        record.update(status="INTERRUPTED" if isinstance(error, (KeyboardInterrupt, InterruptedError)) else "FAILED", error=str(error))
        raise
    finally:
        job.close()
        if process is not None and process.poll() is None: process.wait()
        record.update(finished_utc=utc(), wall_seconds=time.perf_counter() - began, sleep_guard_released=prevent_sleep(False))
        save(output, record)
    if args.pilot:
        save(protocol, {"created_utc": utc(), "pilot_status": record["status"], "pilot_aad_bytes": goal,
                        "pilot_seconds": record["seconds"], "full_aad_bytes": FULL, "limit": LIMIT,
                        "estimated_full_seconds": record["seconds"] * FULL / goal,
                        "full_input_exceeds_process_memory": FULL > LIMIT, "two_real_full_aad_reads": True})
    print(json.dumps({key: record[key] for key in ("status", "aad_bytes", "seconds", "peak_working_set_bytes", "tag", "matches_independent")}), flush=True)


if __name__ == "__main__": main()
