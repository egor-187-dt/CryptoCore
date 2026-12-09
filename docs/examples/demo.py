"""Executable public-fixture demonstration of the documented CLI and API.

Does not run the long regression, reuse production secrets or overwrite a run.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", type=Path, default=Path(sys.executable).parent / ("cryptocore.exe" if os.name == "nt" else "cryptocore"))
    parser.add_argument("--work-dir", type=Path, required=True)
    args = parser.parse_args(); work = args.work_dir.resolve(); work.mkdir(parents=True, exist_ok=False)
    cli = args.cli.resolve(); commands = []
    def run(arguments, expected=0):
        command = [str(cli), *map(str, arguments)]
        result = subprocess.run(command, cwd=work, capture_output=True, timeout=60)
        commands.append({"command": command, "exit_code": result.returncode, "stdout": result.stdout.decode("utf-8", "replace"), "stderr": result.stderr.decode("utf-8", "replace")})
        if result.returncode != expected: raise RuntimeError("Unexpected demo result: " + str(commands[-1]))
        return result
    data = b"CryptoCore public demonstration\r\n\x00\xff" + bytes(range(256))
    (work / "message.bin").write_bytes(data)
    # Published NIST/RFC-style inputs, never actual user credentials.
    key = "2b7e151628aed2a6abf7158809cf4f3c"; mac_key = "0b" * 20
    modes = ("ecb", "cbc", "cfb", "ofb", "ctr", "gcm")
    for mode in modes:
        base = ["--algorithm", "aes", "--mode", mode, "--key", key]
        if mode == "gcm": base += ["--aad", "aabbcc"]
        run(base + ["--encrypt", "--input", "message.bin", "--output", mode + ".enc"])
        run(base + ["--decrypt", "--input", mode + ".enc", "--output", mode + ".out"])
        if (work / (mode + ".out")).read_bytes() != data: raise RuntimeError("Demo roundtrip mismatch")
    for algorithm, reference in (("sha256", hashlib.sha256), ("sha3-256", hashlib.sha3_256)):
        result = run(["dgst", "--algorithm", algorithm, "--input", "message.bin"])
        expected = f"{reference(data).hexdigest()}  message.bin\n".encode()
        if result.stdout != expected: raise RuntimeError("Demo independent digest mismatch")
        run(["dgst", "--algorithm", algorithm, "--input", "message.bin", "--output", algorithm + ".sum"])
        if (work / (algorithm + ".sum")).read_bytes() != expected: raise RuntimeError("Demo digest record mismatch")
    base = ["dgst", "--hmac", "--key", mac_key, "--input", "message.bin"]
    run(base + ["--output", "message.mac"])
    if (work / "message.mac").read_bytes() != f"{hmac.digest(bytes.fromhex(mac_key), data, 'sha256').hex()} message.bin\n".encode(): raise RuntimeError("Demo independent HMAC mismatch")
    run(base + ["--verify", "message.mac"])
    changed = bytes([data[0] ^ 1]) + data[1:]; (work / "message.bin").write_bytes(changed)
    failure = run(base + ["--verify", "message.mac"], expected=1)
    if failure.stdout: raise RuntimeError("Failed verification emitted success output")
    (work / "message.bin").write_bytes(data)
    frame = bytearray((work / "gcm.enc").read_bytes()); frame[-1] ^= 1
    (work / "tampered.gcm").write_bytes(frame); (work / "protected.out").write_bytes(b"KEEP")
    failure = run(["--algorithm", "aes", "--mode", "gcm", "--key", key, "--aad", "aabbcc", "--decrypt", "--input", "tampered.gcm", "--output", "protected.out"], expected=1)
    if failure.stdout or (work / "protected.out").read_bytes() != b"KEEP": raise RuntimeError("Failed GCM exposed/damaged output")
    result = run(["derive", "--algorithm", "pbkdf2", "--password", "passwd", "--salt", "73616c74", "--iterations", "1", "--length", "64", "--output", "derived.key"])
    expected = hashlib.pbkdf2_hmac("sha256", b"passwd", b"salt", 1, 64)
    if (work / "derived.key").read_bytes() != expected or result.stdout != (expected.hex() + "  73616c74\n").encode(): raise RuntimeError("Demo PBKDF2/output mismatch")
    from cryptocore.kdf import derive_key
    from cryptocore.aead.encrypt_then_mac import EncryptThenMAC
    master = expected[:32]; ke = derive_key(master, "encryption", 16); km = derive_key(master, "authentication", 32)
    if ke != hmac.digest(master, b"encryption\0\0\0\1", "sha256")[:16] or km != hmac.digest(master, b"authentication\0\0\0\1", "sha256"): raise RuntimeError("Demo hierarchy mismatch")
    etm = EncryptThenMAC(ke, km); iv = bytes(range(16)); frame = etm.encrypt(data, iv, b"public demo")
    if etm.decrypt(frame, iv, b"public demo") != data: raise RuntimeError("Demo EtM mismatch")
    result = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "status": "PASSED", "public_test_fixtures_only": True,
              "modes": list(modes), "hashes_independently_checked": 2, "hmac_tamper_rejected": True, "gcm_tamper_preserved_output": True,
              "pbkdf2_rfc7914_example": True, "raw_key_no_salt": True, "hierarchy_separate_contexts": True, "etm": True, "commands": commands}
    with (work / "demo_results.json").open("x", encoding="utf-8") as stream: json.dump(result, stream, indent=2); stream.write("\n")
    print(json.dumps({k:v for k,v in result.items() if k != "commands"}))


if __name__ == "__main__": main()
