"""Build and verify an isolated wheel installation without changing global Python."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import venv
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", required=True, choices=("sprint4", "sprint4_final", "sprint5", "stage2"))
    parser.add_argument("--full-tests", action="store_true")
    args = parser.parse_args()
    report_path = ROOT / f"verification/{args.phase}_packaging.json"
    if report_path.exists() or report_path.with_suffix(".log").exists():
        parser.error("Report/log exists; preserve it and choose a new phase/workspace")
    workspace = ROOT / "artifacts/stage2" / (args.phase + "_packaging")
    workspace.mkdir(parents=True, exist_ok=True)
    wheel_dir = workspace / "wheels"
    wheel_dir.mkdir(exist_ok=True)
    report = {"timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "status": "FAILED", "phase": args.phase, "commands": []}
    log = []

    def run(command, *, cwd=workspace, expected=0):
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        result = subprocess.run([str(x) for x in command], cwd=cwd, env=env, capture_output=True)
        record = {"command": [str(x) for x in command], "cwd": str(cwd), "exit_code": result.returncode,
                  "stdout": result.stdout.decode("utf-8", errors="replace"),
                  "stderr": result.stderr.decode("utf-8", errors="replace")}
        report["commands"].append(record)
        log.append(json.dumps(record, ensure_ascii=False, indent=2))
        if result.returncode != expected:
            raise RuntimeError(f"Unexpected exit {result.returncode} (expected {expected}): {command[0]}")
        return result

    try:
        run([sys.executable, "-m", "pip", "wheel", "--no-build-isolation", "--no-deps", ROOT,
             "--wheel-dir", wheel_dir])
        wheels = list(wheel_dir.glob("cryptocore-*.whl"))
        if len(wheels) != 1:
            raise RuntimeError("Expected exactly one project wheel")
        wheel = wheels[0]
        dependency = ROOT / "artifacts/stage1_audit/wheels/pycryptodome-4.3.0-cp39-abi3-win_amd64.whl"
        if not dependency.is_file():
            raise RuntimeError("Offline dependency wheel missing; provide it explicitly before retrying")
        environment = workspace / "venv"
        if environment.exists():
            raise RuntimeError("Verification venv already exists; use a separate phase directory for a new run")
        venv.EnvBuilder(with_pip=True).create(environment)
        python = environment / "Scripts/python.exe"
        cli = environment / "Scripts/cryptocore.exe"
        run([python, "-m", "pip", "install", "--no-index", "--no-deps", dependency, wheel])
        run([python, "-m", "pip", "check"])
        with zipfile.ZipFile(wheel) as archive:
            members = archive.namelist()
            required = ["cryptocore/hash/sha256.py", "cryptocore/hash/sha3_256.py",
                        "cryptocore/hash/_sha256.py", "cryptocore/hash/_keccak.py",
                        "cryptocore/dgst.py", "cryptocore/digest_io.py"]
            if args.phase == "sprint5":
                required += ["cryptocore/mac/__init__.py", "cryptocore/mac/hmac.py", "cryptocore/mac_io.py"]
            if not set(required) <= set(members):
                raise RuntimeError("Wheel omitted a hashing implementation file")
            # Verify the previous sprints too, not just the six new hash/IO files.
            required = sorted(p.relative_to(ROOT / "src").as_posix()
                              for p in (ROOT / "src/cryptocore").rglob("*.py"))
            for relative in required:
                if archive.read(relative) != (ROOT / "src" / relative).read_bytes():
                    raise RuntimeError(f"Wheel source differs: {relative}")
        report.update({"wheel": str(wheel.relative_to(ROOT)), "wheel_bytes": wheel.stat().st_size,
                       "wheel_sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
                       "wheel_members": members, "required_sources_match": True})
        api_script = workspace / "check_api.py"
        api_script.write_text('''import hashlib, json, pathlib, sys
from cryptocore.hash import SHA256, SHA3_256
import cryptocore
root = pathlib.Path(sys.prefix).resolve()
location = pathlib.Path(cryptocore.__file__).resolve()
assert location.is_relative_to(root), (root, location)
cases = 0
for cls, oracle in ((SHA256, hashlib.sha256), (SHA3_256, hashlib.sha3_256)):
    for length in (0, 1, 55, 56, 63, 64, 65, 135, 136, 137, 10000):
        data = bytes(i % 251 for i in range(length))
        context = cls()
        for pos in range(0, length, 7): context.update(data[pos:pos+7])
        assert context.digest() == oracle(data).digest()
        assert context.hexdigest() == oracle(data).hexdigest()
        cases += 1
hmac_cases = 0
if sys.argv[-1] == "sprint5":
    import hmac
    from cryptocore.mac import HMAC
    for key_length in (0, 16, 64, 100, 131):
        key = bytes(range(key_length))
        for length in (0, 65, 65537):
            data = bytes(i % 251 for i in range(length))
            context = HMAC(key)
            for pos in range(0, length, 4096): context.update(data[pos:pos+4096])
            expected = hmac.digest(key, data, "sha256")
            assert context.digest() == expected
            assert context.hexdigest() == expected.hex()
            assert context.verify(expected)
            hmac_cases += 1
print(json.dumps({"package":str(location), "prefix":str(root), "hash_api_cases":cases, "hmac_api_cases":hmac_cases}))
''', encoding="utf-8")
        report["api"] = json.loads(run([python, api_script, args.phase]).stdout)
        source = workspace / "binary.bin"
        source.write_bytes(bytes(range(256)) + b"\r\n\x00\xff")
        examples = 0
        for algorithm, oracle in (("sha256", hashlib.sha256), ("sha3-256", hashlib.sha3_256)):
            expected = f"{oracle(source.read_bytes()).hexdigest()}  {source}\n".encode("utf-8")
            command = [cli, "dgst", "--algorithm", algorithm, "--input", source]
            if run(command).stdout != expected:
                raise RuntimeError("Installed CLI digest stdout differs")
            output = workspace / (algorithm + ".txt")
            if run(command + ["--output", output]).stdout or output.read_bytes() != expected:
                raise RuntimeError("Installed CLI output file differs")
            output.write_bytes(b"KEEP")
            run([cli, "dgst", "--algorithm", algorithm, "--input", workspace / "missing", "--output", output], expected=1)
            if output.read_bytes() != b"KEEP":
                raise RuntimeError("Installed CLI damaged output on input error")
            examples += 3
        key = "2b7e151628aed2a6abf7158809cf4f3c"
        for mode in ("ecb", "cbc", "cfb", "ofb", "ctr"):
            encrypted, restored = workspace / f"{mode}.enc", workspace / f"{mode}.restored"
            run([cli, "--algorithm", "aes", "--mode", mode, "--encrypt", "--key", key,
                 "--input", source, "--output", encrypted])
            run([cli, "--algorithm", "aes", "--mode", mode, "--decrypt", "--key", key,
                 "--input", encrypted, "--output", restored])
            if restored.read_bytes() != source.read_bytes():
                raise RuntimeError("Installed AES round trip differs")
        report.update({"digest_cli_cases": examples, "aes_roundtrip_modes": 5})
        if args.phase == "sprint5":
            import hmac
            key = bytes(range(100))
            expected = f"{hmac.digest(key, source.read_bytes(), 'sha256').hex()} {source}\n".encode("utf-8")
            command = [cli, "dgst", "--algorithm", "sha256", "--hmac", "--key", key.hex(), "--input", source]
            macfile = workspace / "expected.mac"
            if run(command).stdout != expected:
                raise RuntimeError("Installed HMAC stdout differs")
            if run(command + ["--output", macfile]).stdout or macfile.read_bytes() != expected:
                raise RuntimeError("Installed HMAC output differs")
            if run(command + ["--verify", macfile]).stdout != b"[OK] HMAC verification successful\n":
                raise RuntimeError("Installed HMAC verification differs")
            original = source.read_bytes()
            source.write_bytes(bytes([original[0] ^ 1]) + original[1:])
            run(command + ["--verify", macfile], expected=1)
            source.write_bytes(original)
            wrong_key = command.copy()
            wrong_key[6] = (b"\xff" * 100).hex()
            run(wrong_key + ["--verify", macfile], expected=1)
            macfile.write_bytes(b"0" * 64 + b" ignored\n")
            run(command + ["--verify", macfile], expected=1)
            report["hmac_cli_cases"] = 6
        if args.full_tests:
            run([python, ROOT / "tests/run_tests.py", "--report",
                 ROOT / f"verification/{args.phase}_wheel_tests.json"], cwd=ROOT)
        report["status"] = "PASSED"
    except BaseException as error:
        report["error"] = str(error)
        raise
    finally:
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        report_path.with_suffix(".log").write_text("\n".join(log), encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key not in ("commands", "wheel_members")}, indent=2), flush=True)


if __name__ == "__main__":
    main()
