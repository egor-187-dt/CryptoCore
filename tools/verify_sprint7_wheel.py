"""Build isolated offline wheel and execute real S1-S7 regression from it."""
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
    from windows_limits import prevent_sleep
    work = ROOT / "artifacts/sprint7/packaging"
    report_path = ROOT / "verification/sprint7_packaging.json"
    if work.exists() or report_path.exists(): raise FileExistsError("Preserve existing packaging run")
    work.mkdir(parents=True)
    wheel_dir = work / "wheels"; wheel_dir.mkdir()
    report = {"started_utc": datetime.now(timezone.utc).isoformat(), "status": "FAILED", "commands": []}

    def run(command, expected=0, cwd=work, progress=False):
        env = os.environ.copy(); env.pop("PYTHONPATH", None)
        command = [str(v) for v in command]
        if progress:
            # Test runner writes its exact adjacent log; relay live progress.
            result = subprocess.run(command, cwd=cwd, env=env)
            stdout = stderr = "See verification/sprint7_wheel_tests.log"
        else:
            result = subprocess.run(command, cwd=cwd, env=env, capture_output=True)
            stdout, stderr = result.stdout.decode("utf-8", "replace"), result.stderr.decode("utf-8", "replace")
        report["commands"].append({"command": command, "cwd": str(cwd), "exit_code": result.returncode, "stdout": stdout, "stderr": stderr})
        print(json.dumps({"command": command, "exit_code": result.returncode}), flush=True)
        if result.returncode != expected: raise RuntimeError("Unexpected exit; inspect packaging report")
        return result

    try:
        report["sleep_guard_requested"] = prevent_sleep(True)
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
            metadata = archive.read(next(n for n in archive.namelist() if n.endswith("/METADATA")))
            report["metadata_sha256"] = hashlib.sha256(metadata).hexdigest()
        report.update(wheel=str(wheel.relative_to(ROOT)), wheel_sha256=hashlib.sha256(wheel.read_bytes()).hexdigest(),
                      wheel_bytes=wheel.stat().st_size, source_files_match=len(sources))
        script = work / "check_installed.py"
        script.write_text('''import hashlib, hmac, importlib.metadata, json, pathlib, sys
import cryptocore
from cryptocore.kdf import pbkdf2_hmac_sha256, derive_key
location = pathlib.Path(cryptocore.__file__).resolve()
assert location.is_relative_to(pathlib.Path(sys.prefix).resolve())
assert importlib.metadata.version("cryptocore") == cryptocore.__version__ == "0.3.0"
cases = 0
for length in (1,16,31,32,33,63,64,65,100):
 actual = pbkdf2_hmac_sha256(b"installed", b"salt", 2, length)
 assert actual == hashlib.pbkdf2_hmac("sha256",b"installed",b"salt",2,length)
 expected=b"".join(hmac.digest(b"master",b"context"+i.to_bytes(4,"big"),"sha256") for i in range(1,(length+31)//32+1))[:length]
 assert derive_key(b"master","context",length) == expected
 cases += 1
print(json.dumps({"package":str(location),"prefix":sys.prefix,"kdf_and_hierarchy_cases":cases,"version":cryptocore.__version__}))
''', encoding="utf-8")
        report["api"] = json.loads(run([python, script]).stdout)
        destination = work / "derived.key"
        command = [cli, "derive", "--password", "public-installed", "--salt", "0001", "--iterations", "2", "--length", "33", "--output", destination]
        actual = run(command)
        expected = hashlib.pbkdf2_hmac("sha256", b"public-installed", b"\x00\x01", 2, 33)
        if destination.read_bytes() != expected or actual.stdout != f"{expected.hex()}  0001\n".encode():
            raise RuntimeError("Installed derive output mismatch")
        failure = run([cli, "derive", "--password", "public-installed", "--iterations", "1000001", "--output", destination], expected=2)
        if failure.stdout or destination.read_bytes() != expected: raise RuntimeError("Failed derive damaged output")
        report["cli_binary_output_and_error_preservation"] = True
        fixture = json.loads((ROOT / "tests/vectors/rfc7914_pbkdf2_sha256.json").read_text())["vectors"][0]
        example_base = [cli, "derive", "--password", "passwd", "--salt", "73616c74", "--iterations", "1", "--length", "64"]
        for extra in ([], ["--algorithm", "pbkdf2", "--output", work / "documented.key"]):
            example = run(example_base + extra)
            if example.stdout != (fixture["expected_hex"] + "  73616c74\n").encode(): raise RuntimeError("Documented example mismatch")
        if (work / "documented.key").read_bytes().hex() != fixture["expected_hex"]: raise RuntimeError("Documented raw output mismatch")
        report["documented_rfc_example_commands_verified"] = 2
        run([python, ROOT / "tests/run_tests.py", "--report", ROOT / "verification/sprint7_wheel_tests.json"], cwd=ROOT, progress=True)
        result = json.loads((ROOT / "verification/sprint7_wheel_tests.json").read_text())
        previous = json.loads((ROOT / "verification/sprint6_wheel_tests.json").read_text())
        if not result["complete"] or not set(previous["passed_ids"]) <= set(result["passed_ids"]):
            raise RuntimeError("Previous 126 regression tests not retained")
        report.update(status="PASSED", full_regression_tests=result["tests_run"], previous_126_passed=True)
    except BaseException as error:
        report["error"] = str(error)
        raise
    finally:
        report["finished_utc"] = datetime.now(timezone.utc).isoformat()
        report["sleep_guard_released"] = prevent_sleep(False)
        with report_path.open("x", encoding="utf-8") as stream: json.dump(report, stream, indent=2); stream.write("\n")
    print(json.dumps({k:v for k,v in report.items() if k != "commands"}), flush=True)


if __name__ == "__main__": main()
