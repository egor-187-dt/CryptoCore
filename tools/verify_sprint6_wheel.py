"""Build a separate offline wheel installation and run the entire regression."""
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
    work = ROOT / "artifacts/sprint6/packaging"
    report_path = ROOT / "verification/sprint6_packaging.json"
    if work.exists() or report_path.exists(): raise FileExistsError("Preserve existing packaging run")
    work.mkdir(parents=True)
    wheel_dir = work / "wheels"; wheel_dir.mkdir()
    report = {"started_utc": datetime.now(timezone.utc).isoformat(), "status": "FAILED", "commands": []}

    def run(command, expected=0, cwd=work):
        env = os.environ.copy(); env.pop("PYTHONPATH", None)
        result = subprocess.run([str(v) for v in command], cwd=cwd, env=env, capture_output=True)
        report["commands"].append({"command": [str(v) for v in command], "cwd": str(cwd), "exit_code": result.returncode,
                                    "stdout": result.stdout.decode("utf-8", "replace"), "stderr": result.stderr.decode("utf-8", "replace")})
        print(json.dumps({"command": [str(v) for v in command], "exit_code": result.returncode}), flush=True)
        if result.returncode != expected: raise RuntimeError("Unexpected command exit; inspect packaging report")
        return result

    try:
        run([sys.executable, "-m", "pip", "wheel", "--no-build-isolation", "--no-deps", ROOT, "--wheel-dir", wheel_dir])
        wheels = list(wheel_dir.glob("cryptocore-*.whl"))
        if len(wheels) != 1: raise RuntimeError("Expected one wheel")
        wheel = wheels[0]
        dependency = ROOT / "artifacts/stage1_audit/wheels/pycryptodome-4.3.0-cp39-abi3-win_amd64.whl"
        if not dependency.is_file(): raise RuntimeError("Offline dependency wheel unavailable")
        environment = work / "venv"; venv.EnvBuilder(with_pip=True).create(environment)
        python, cli = environment / "Scripts/python.exe", environment / "Scripts/cryptocore.exe"
        run([python, "-m", "pip", "install", "--no-index", "--no-deps", dependency, wheel])
        run([python, "-m", "pip", "check"])
        sources = {p.relative_to(ROOT / "src").as_posix(): p for p in (ROOT / "src/cryptocore").rglob("*.py")}
        with zipfile.ZipFile(wheel) as archive:
            for name, path in sources.items():
                if archive.read(name) != path.read_bytes(): raise RuntimeError("Wheel source mismatch: " + name)
            metadata_name = next(name for name in archive.namelist() if name.endswith("/METADATA"))
            report["metadata_sha256"] = hashlib.sha256(archive.read(metadata_name)).hexdigest()
        report.update(wheel=str(wheel.relative_to(ROOT)), wheel_sha256=hashlib.sha256(wheel.read_bytes()).hexdigest(),
                      wheel_bytes=wheel.stat().st_size, source_files_match=len(sources))
        script = work / "check_installed.py"
        script.write_text('''import json, pathlib, sys, importlib.metadata
import cryptocore
from Crypto.Cipher import AES
from cryptocore.modes.gcm import encrypt, decrypt
from cryptocore.aead.encrypt_then_mac import EncryptThenMAC
location = pathlib.Path(cryptocore.__file__).resolve()
assert location.is_relative_to(pathlib.Path(sys.prefix).resolve())
assert importlib.metadata.version("cryptocore") == "0.2.0"
key=bytes(range(16)); mac=bytes(range(32,64)); cases=0
for nlen in (1,12,128):
 for size in (0,1,16,17,1025):
  nonce=bytes(range(nlen)); data=bytes(i%251 for i in range(size)); aad=b"\\x00installed\\xff"
  reference=AES.new(key,AES.MODE_GCM,nonce=nonce);reference.update(aad)
  expected=reference.encrypt_and_digest(data)
  assert encrypt(key,nonce,data,aad)==expected
  assert decrypt(key,nonce,*expected,aad)==data
  cases+=1
etm=EncryptThenMAC(key,mac)
assert etm.decrypt(etm.encrypt(b"installed",bytes(16),b"aad"),bytes(16),b"aad")==b"installed"
print(json.dumps({"package":str(location),"prefix":sys.prefix,"gcm_api_cases":cases,"etm_api_cases":1}))
''', encoding="utf-8")
        report["api"] = json.loads(run([python, script]).stdout)
        source, encrypted, restored = work / "message.bin", work / "cipher.bin", work / "plain.bin"
        source.write_bytes(bytes(range(256)) + b"\x00\xff\r\n")
        base = [cli, "--algorithm", "aes", "--mode", "gcm", "--key", bytes(range(16)).hex(), "--aad", "00ff"]
        run(base + ["--encrypt", "--input", source, "--output", encrypted])
        run(base + ["--decrypt", "--input", encrypted, "--output", restored])
        if restored.read_bytes() != source.read_bytes(): raise RuntimeError("Installed CLI roundtrip mismatch")
        frame = encrypted.read_bytes(); encrypted.write_bytes(frame[:-1] + bytes([frame[-1] ^ 1]))
        restored.write_bytes(b"KEEP")
        failure = run(base + ["--decrypt", "--input", encrypted, "--output", restored], expected=1)
        if failure.stdout or restored.read_bytes() != b"KEEP": raise RuntimeError("Authentication failure exposed/damaged output")
        report["cli_roundtrip_and_tamper"] = True
        run([python, ROOT / "tests/run_tests.py", "--report", ROOT / "verification/sprint6_wheel_tests.json"], cwd=ROOT)
        result = json.loads((ROOT / "verification/sprint6_wheel_tests.json").read_text())
        previous = json.loads((ROOT / "verification/sprint5_wheel_tests.json").read_text())
        if not result["complete"] or not set(previous["passed_ids"]) <= set(result["passed_ids"]):
            raise RuntimeError("Previous regression not retained")
        report.update(status="PASSED", full_regression_tests=result["tests_run"], previous_104_passed=True)
    except BaseException as error:
        report["error"] = str(error)
        raise
    finally:
        report["finished_utc"] = datetime.now(timezone.utc).isoformat()
        with report_path.open("x", encoding="utf-8") as stream: json.dump(report, stream, indent=2); stream.write("\n")
    print(json.dumps({k:v for k,v in report.items() if k != "commands"}), flush=True)


if __name__ == "__main__": main()
