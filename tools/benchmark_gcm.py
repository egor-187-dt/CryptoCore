"""Small repeatable GF/GCM performance measurements, no production key data."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import random
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def main():
    from cryptocore.modes.gcm import gf_multiply, _Multiplier, encrypt, GCMAuthenticator
    path = ROOT / "verification/sprint6_benchmark.json"
    if path.exists(): raise FileExistsError("Preserve benchmark")
    rng = random.Random(638)
    h, values = rng.getrandbits(128), [rng.getrandbits(128) for _ in range(4096)]
    start = time.perf_counter(); table = _Multiplier(h); setup = time.perf_counter() - start
    start = time.perf_counter(); reference = [gf_multiply(v, h) for v in values]; serial = time.perf_counter() - start
    start = time.perf_counter(); results = [table(v) for v in values]; lookup = time.perf_counter() - start
    if results != reference: raise RuntimeError("GF implementations disagree")
    data = bytes(range(256)) * 4096
    start = time.perf_counter(); ciphertext, tag = encrypt(bytes(range(16)), bytes(range(12)), data); encryption = time.perf_counter() - start
    start = time.perf_counter(); auth = GCMAuthenticator(bytes(range(16)), bytes(range(12))); auth.update_aad(data); auth.finalize(); aad = time.perf_counter() - start
    record = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "python": sys.version,
              "platform": platform.platform(), "processor": platform.processor(), "gf_elements": len(values),
              "table_setup_seconds": setup, "serial_GF_seconds": serial, "table_GF_seconds": lookup,
              "table_GF_speedup": serial / lookup, "processed_bytes": len(data),
              "encrypt_seconds": encryption, "encrypt_bytes_per_second": len(data) / encryption,
              "aad_seconds": aad, "aad_bytes_per_second": len(data) / aad,
              "source_sha256": hashlib.sha256((ROOT / "src/cryptocore/modes/gcm.py").read_bytes()).hexdigest(),
              "interpretation": "Reference bit-serial GF versus equal-result table multiplication; not a claim of changing an accepted algorithm"}
    path.write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps(record))


if __name__ == "__main__": main()
