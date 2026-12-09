"""Measure all runtime modules, including real CLI subprocesses, without overwriting evidence."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

from windows_limits import prevent_sleep

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--python", type=Path, default=Path(sys.executable), help="Python of the separately installed wheel")
    args = parser.parse_args()
    if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.run_id) is None: parser.error("Invalid run-id")
    work = ROOT / "artifacts/sprint8/coverage" / args.run_id
    report_path = ROOT / f"verification/sprint8_coverage_{args.run_id}.json"
    tests_path = ROOT / f"verification/sprint8_tests_{args.run_id}.json"
    if work.exists() or report_path.exists() or tests_path.exists(): raise FileExistsError("Preserve existing coverage run")
    work.mkdir(parents=True)
    env = os.environ.copy(); env.pop("PYTHONPATH", None)
    env["CRYPTOCORE_COVERAGE_DATA"] = str(work / ".coverage")
    interpreter = args.python.resolve()
    config = ROOT / ".coveragerc"
    record = {"started_utc": datetime.now(timezone.utc).isoformat(), "status": "NOT_VERIFIED", "commands": [],
              "scope": "All runtime modules, CLI/IO included, no module/line/branch exclusions", "metric_contract": "User-approved C25: separately >90% statements and >90% branches, not all execution paths",
              "config_sha256": hashlib.sha256(config.read_bytes()).hexdigest()}
    start = time.perf_counter()
    def run(command, allow_failure=False):
        command = [str(v) for v in command]
        result = subprocess.run(command, cwd=ROOT, env=env)
        record["commands"].append({"command": command, "exit_code": result.returncode})
        if result.returncode and not allow_failure: raise RuntimeError("Coverage command failed")
        return result.returncode
    try:
        record["sleep_guard_requested"] = prevent_sleep(True)
        regression_code = run([interpreter, "-B", "-m", "coverage", "run", "--rcfile", config, ROOT / "tests/run_tests.py", "--report", tests_path], allow_failure=True)
        raw_files = list(work.glob(".coverage.*"))
        snapshots = work / "process_snapshots"; snapshots.mkdir()
        for path in raw_files: shutil.copyfile(path, snapshots / path.name)
        run([interpreter, "-m", "coverage", "combine", "--keep", "--rcfile", config])
        # Coverage 7.18 reports also auto-combine: retain process data there too.
        run([interpreter, "-m", "coverage", "json", "--keep-combined", "--rcfile", config, "-o", work / "coverage.json", "--pretty-print"])
        run([interpreter, "-m", "coverage", "html", "--keep-combined", "--rcfile", config, "-d", work / "html"])
        run([interpreter, "-m", "coverage", "xml", "--keep-combined", "--rcfile", config, "-o", work / "coverage.xml"])
        run([interpreter, "-m", "coverage", "report", "--keep-combined", "--rcfile", config, "--show-missing"])
        data = json.loads((work / "coverage.json").read_text()); totals = data["totals"]
        files = data["files"]
        expected = {p.relative_to(ROOT / "src").as_posix() for p in (ROOT / "src/cryptocore").rglob("*.py")}
        measured = {name.replace("\\", "/").split("cryptocore/", 1)[-1] for name in files}
        if {name.split("cryptocore/", 1)[-1] for name in expected} != measured: raise RuntimeError("Coverage module inventory mismatch")
        lines_pass = totals["covered_lines"] * 10 > totals["num_statements"] * 9
        branches_pass = totals["covered_branches"] * 10 > totals["num_branches"] * 9
        tests = json.loads(tests_path.read_text())
        record.update(status="PASSED" if regression_code == 0 and tests["complete"] and lines_pass and branches_pass else "INCOMPLETE",
                      coverage_version=data["meta"]["version"], core="sysmon", runtime_modules=len(files),
                      totals=totals, line_percent=100*totals["covered_lines"]/totals["num_statements"],
                      branch_percent=100*totals["covered_branches"]/totals["num_branches"],
                      lines_strictly_above_90=lines_pass, branches_strictly_above_90=branches_pass,
                      per_module={name: details["summary"] for name, details in files.items()},
                      regression={k:tests[k] for k in ("tests_run", "passed", "failures", "errors", "skipped", "elapsed_seconds")},
                      raw_data_files=len(raw_files), process_snapshot_files=len(list(snapshots.iterdir())),
                      interpreter=str(interpreter),
                      local_artifacts={name: str((work / name).relative_to(ROOT)) for name in ("coverage.json", "coverage.xml", "html/index.html")})
    except BaseException as error:
        record.update(status="INTERRUPTED" if isinstance(error, KeyboardInterrupt) else "ERROR", error=str(error))
        raise
    finally:
        record.update(finished_utc=datetime.now(timezone.utc).isoformat(), wall_seconds=time.perf_counter()-start,
                      sleep_guard_released=prevent_sleep(False))
        with report_path.open("x", encoding="utf-8") as stream: json.dump(record, stream, indent=2); stream.write("\n")
    print(json.dumps({k:v for k,v in record.items() if k not in ("commands", "per_module")}), flush=True)
    return 0 if record["status"] == "PASSED" else 2


if __name__ == "__main__": sys.exit(main())
