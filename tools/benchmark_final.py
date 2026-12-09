"""Small sequential AES/hash measurements; no repeated STS, >1GB or 1M KDF run."""
from datetime import datetime, timezone
import argparse
import hashlib
import json
from pathlib import Path
import platform
import os
import re
import subprocess
import sys
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from cryptocore.digest_io import digest_input
from cryptocore.hash import SHA256, SHA3_256
from cryptocore.modes import create_context
from cryptocore.modes.gcm import GCMEncryptor, GCMDecryptor
from tests.support import KEY, openssl_path, sha3sum_command
from windows_limits import memory_info


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id")
    args=parser.parse_args()
    if args.run_id and re.fullmatch(r"[A-Za-z0-9_-]{1,64}",args.run_id) is None: parser.error("Invalid run-id")
    work = ROOT / "artifacts/sprint8/benchmark"
    destination = ROOT / "verification/sprint8_benchmark.json"
    if args.run_id:
        work=work/args.run_id
        destination=ROOT/f"verification/sprint8_benchmark_{args.run_id}.json"
    if work.exists() or destination.exists(): raise FileExistsError("Preserve existing benchmark")
    work.mkdir(parents=True)
    record = {"started_utc": datetime.now(timezone.utc).isoformat(), "status": "FAILED", "python": sys.version,
              "platform": platform.platform(), "processor": platform.processor(), "public_test_fixtures_only": True,
              "sizes": [4096, 65536, 1048576], "aes": [], "hashes": [], "time_SLA": None,
              "timing_scope": "Own operations in process; external hash timings include process startup. Memory is cumulative peak of this measurement process, not per-operation isolation."}
    try:
        openssl = openssl_path()
        sha256sum = Path(openssl).with_name("sha256sum.exe") if openssl else None
        sha3sum = sha3sum_command()
        if not sha256sum or not sha256sum.is_file() or not sha3sum: raise RuntimeError("Required external hash tools unavailable")
        for size in record["sizes"]:
            data = (bytes(range(256)) * ((size + 255) // 256))[:size]
            source = work / f"input_{size}.bin"; source.write_bytes(data)
            for mode in ("ecb", "cbc", "cfb", "ofb", "ctr", "gcm"):
                iv = bytes(range(12 if mode == "gcm" else 16)); aad = b"public benchmark"
                began = time.perf_counter()
                if mode == "gcm":
                    enc = GCMEncryptor(KEY, iv); enc.update_aad(aad)
                    cipher = b"".join(enc.update(data[i:i+65536]) for i in range(0, size, 65536)); tag = enc.finalize()
                else:
                    enc = create_context(mode, KEY, True, None if mode == "ecb" else iv)
                    cipher = b"".join(enc.update(data[i:i+65536]) for i in range(0, size, 65536)) + enc.finalize()
                encrypt_seconds = time.perf_counter() - began
                if mode == "gcm":
                    oracle = AES.new(KEY, AES.MODE_GCM, nonce=iv); oracle.update(aad)
                    if oracle.encrypt_and_digest(data) != (cipher, tag): raise RuntimeError("Independent GCM benchmark mismatch")
                else:
                    options = {} if mode == "ecb" else {"iv": iv}
                    if mode == "cfb": options["segment_size"] = 128
                    if mode == "ctr": options = {"nonce": b"", "initial_value": int.from_bytes(iv, "big")}
                    oracle = AES.new(KEY, {"ecb":AES.MODE_ECB,"cbc":AES.MODE_CBC,"cfb":AES.MODE_CFB,"ofb":AES.MODE_OFB,"ctr":AES.MODE_CTR}[mode], **options)
                    if oracle.encrypt(pad(data,16) if mode in ("ecb","cbc") else data) != cipher: raise RuntimeError("Independent AES benchmark mismatch")
                began = time.perf_counter()
                if mode == "gcm":
                    with GCMDecryptor(KEY, iv) as dec:
                        dec.update_aad(aad)
                        for i in range(0,len(cipher),65536): dec.update(cipher[i:i+65536])
                        dec.finalize(tag); chunks=[]
                        while chunk := dec.read(): chunks.append(chunk)
                        plain=b"".join(chunks)
                else:
                    dec=create_context(mode,KEY,False,None if mode=="ecb" else iv)
                    plain=b"".join(dec.update(cipher[i:i+65536]) for i in range(0,len(cipher),65536))+dec.finalize()
                decrypt_seconds=time.perf_counter()-began
                if plain!=data: raise RuntimeError("Benchmark decrypt mismatch")
                record["aes"].append({"mode":mode,"bytes":size,"encrypt_seconds":encrypt_seconds,"decrypt_seconds":decrypt_seconds,
                                      "encrypt_bytes_per_second":size/encrypt_seconds,"decrypt_bytes_per_second":size/decrypt_seconds,"independent_ciphertext_match":True,"roundtrip":True})
            for algorithm, own, reference, command in (("sha256",SHA256,hashlib.sha256,[str(sha256sum),"--binary",str(source)]),
                                                        ("sha3-256",SHA3_256,hashlib.sha3_256,[*sha3sum,"-a","256","--binary",str(source)])):
                began=time.perf_counter(); actual=digest_input(str(source),own()).hex(); seconds=time.perf_counter()-began
                expected=reference(data).hexdigest()
                env=os.environ.copy();env.update(LC_ALL="C",LANG="C")
                began=time.perf_counter(); external=subprocess.run(command,capture_output=True,timeout=60,env=env); external_seconds=time.perf_counter()-began
                # GNU checksum escaped-filename marker precedes the digest on
                # Windows absolute paths. It is formatting, not a digest byte.
                token=external.stdout.split()[0].lstrip(b"\\").decode() if external.stdout.split() else ""
                if external.returncode or token!=expected or actual!=expected: raise RuntimeError("Independent/system hash benchmark mismatch")
                record["hashes"].append({"algorithm":algorithm,"bytes":size,"own_seconds":seconds,"own_bytes_per_second":size/seconds,
                                        "external_seconds_including_startup":external_seconds,"command":command,"exit_code":external.returncode,"digest":actual,"all_match":True,
                                        "external_stdout":external.stdout.decode("utf-8","replace"),"external_stderr":external.stderr.decode("utf-8","replace"),"escaped_filename_marker_normalized":external.stdout.startswith(b"\\")})
        retained=[]
        for count in (10000,100000,1000000):
            path=ROOT/f"verification/sprint7_benchmark_final_20261130_{count}.json"; evidence=json.loads(path.read_text())
            if evidence["status"]!="PASSED" or any(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()!=h for n,h in evidence["source_sha256"].items()): raise RuntimeError("Retained PBKDF2 source differs")
            retained.append({"file":str(path.relative_to(ROOT)),"iterations":count,"dklen":evidence["dklen"],"seconds":evidence["seconds"],"peak_working_set_bytes":evidence["peak_working_set_bytes"],"scope":"Actual preserved S7 run; not rerun or extrapolated in S8"})
        record.update(status="PASSED",pbkdf2_retained=retained,**memory_info(SimpleNamespace(_handle=-1)))
    finally:
        record["finished_utc"]=datetime.now(timezone.utc).isoformat()
        with destination.open("x",encoding="utf-8") as stream: json.dump(record,stream,indent=2);stream.write("\n")
    print(json.dumps({k:v for k,v in record.items() if k not in ("aes","hashes")}),flush=True)


if __name__=="__main__": main()
