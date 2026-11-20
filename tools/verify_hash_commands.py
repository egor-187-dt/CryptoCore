"""Record real external hash commands, including unavailable literal oracles."""
from datetime import datetime, timezone
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests.support import sha3sum_command


def locate(name):
    found = shutil.which(name)
    if found:
        return found
    for folder in (Path("C:/Program Files/Git/usr/bin"), Path("C:/Program Files/Git/mingw64/bin")):
        for suffix in (".exe", ""):
            candidate = folder / (name + suffix)
            if candidate.is_file():
                return str(candidate)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=ROOT / "verification/stage2_system_compatibility.json")
    parser.add_argument("--work-dir", type=Path, default=ROOT / "artifacts/stage2/system_compatibility")
    args = parser.parse_args()
    if args.report.exists():
        parser.error("Report exists; choose a new --report to preserve earlier results")
    folder = args.work_dir
    folder.mkdir(parents=True, exist_ok=True)
    cli = Path(sys.executable).parent / "cryptocore.exe"
    tools = {name: locate(name) for name in ("sha256sum", "sha3sum", "openssl")}
    literal_command = sha3sum_command()
    if literal_command:
        tools["sha3sum"] = literal_command[-1]
    record = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "tools": tools,
              "commands": [], "cases": [], "sha3sum_command": literal_command,
              "literal_sha3sum_status": "NOT_VERIFIED"}

    def run(command):
        # Locale is scoped to these children; neither PATH nor global settings change.
        result = subprocess.run(command, capture_output=True, timeout=60,
                                env={**os.environ, "LC_ALL": "C", "LC_CTYPE": "C", "LANG": "C"})
        record["commands"].append({"command": command, "exit_code": result.returncode,
                                   "stdout": result.stdout.decode("utf-8", errors="replace"),
                                   "stderr": result.stderr.decode("utf-8", errors="replace")})
        if result.returncode:
            raise RuntimeError("External hash command failed; see recorded stdout/stderr")
        return result.stdout

    try:
        if not tools["sha256sum"] or not tools["openssl"]:
            raise RuntimeError("Required installed SHA-256/OpenSSL oracle missing")
        run([tools["sha256sum"], "--version"])
        run([tools["openssl"], "version"])
        if literal_command:
            run(literal_command + ["--version"])
            if len(literal_command) == 2:
                run([literal_command[0], "-v"])
        for index, data in enumerate((b"", b"abc", bytes(range(256)), bytes(range(256)) + b"\r\n\x00\xff")):
            source = folder / f"case{index}.bin"
            source.write_bytes(data)
            for algorithm, oracle in (("sha256", hashlib.sha256), ("sha3-256", hashlib.sha3_256)):
                own = run([str(cli), "dgst", "--algorithm", algorithm, "--input", source.as_posix()])
                expected = oracle(data).hexdigest()
                if own != (expected + "  " + source.as_posix() + "\n").encode("utf-8"):
                    raise RuntimeError("CryptoCore digest or exact output format differs")
                if algorithm == "sha256":
                    external = run([tools["sha256sum"], source.as_posix()])
                    digest = external.split()[0].decode()
                    command_name = "sha256sum"
                    if index < 3:
                        text_mode = run([tools["sha256sum"], "--text", source.as_posix()])
                        if text_mode.replace(b"\r\n", b"\n") != own:
                            raise RuntimeError("sha256sum text-record format differs")
                else:
                    external = run([tools["openssl"], "dgst", "-sha3-256", source.as_posix()])
                    digest = external.split()[-1].decode()
                    command_name = "openssl dgst -sha3-256"
                    if literal_command:
                        literal = run(literal_command + ["-a", "256", "-b", source.as_posix()])
                        if literal.split()[0].decode() != expected:
                            raise RuntimeError("Literal sha3sum comparison failed")
                        if index < 3:
                            default_mode = run(literal_command + ["-a", "256", source.as_posix()])
                            if default_mode.split()[0].decode() != expected:
                                raise RuntimeError("Default sha3sum digest differs")
                            text_mode = run(literal_command + ["-a", "256", "-t", source.as_posix()])
                            if text_mode.replace(b"\r\n", b"\n") != own:
                                raise RuntimeError("sha3sum explicit text-record format differs")
                if digest != expected:
                    raise RuntimeError("Independent system hash differs")
                record["cases"].append({"algorithm": algorithm, "bytes": len(data), "digest": expected,
                                        "system_command": command_name, "status": "PASSED",
                                        "normalization": "Digest extracted; GNU Windows binary '*' and OpenSSL labels are not part of m4 output"})
        record["status"] = "PASSED"
        if literal_command:
            record["literal_sha3sum_status"] = "PASSED"
        else:
            record["literal_sha3sum_reason"] = "sha3sum not installed; real OpenSSL SHA3-256 comparison does not silently replace the literal m4 oracle"
    except BaseException as error:
        record.update(status="FAILED", error=str(error))
        raise
    finally:
        args.report.write_text(
            json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in record.items() if key != "commands"}, indent=2), flush=True)


if __name__ == "__main__":
    main()
