"""Final independent wheel installation, foreign-cwd smoke and full covered regression.

Prepare first, inspect/pilot the installed measurement, then finish sequentially.
Existing artifacts/reports are never overwritten. No source imports are injected.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import venv
import zipfile

ROOT=Path(__file__).resolve().parents[1]


def save(path,data):
    with path.open("x",encoding="utf-8") as stream: json.dump(data,stream,indent=2);stream.write("\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    phase=parser.add_mutually_exclusive_group(required=True)
    phase.add_argument("--prepare",action="store_true");phase.add_argument("--finish",action="store_true")
    parser.add_argument("--run-id",default="final")
    parser.add_argument("--coverage-run-id",help="Separate final measurement ID from preserved preparation attempts")
    args=parser.parse_args()
    if re.fullmatch(r"[A-Za-z0-9_-]{1,64}",args.run_id) is None: parser.error("Invalid run-id")
    suffix="" if args.run_id=="final" else "_"+args.run_id
    coverage_id=args.coverage_run_id or args.run_id
    if re.fullmatch(r"[A-Za-z0-9_-]{1,64}",coverage_id) is None: parser.error("Invalid coverage run-id")
    work=ROOT/"artifacts/sprint8/packaging"/args.run_id
    prepared=ROOT/f"verification/sprint8_packaging_prepared{suffix}.json"
    coverage_suffix="" if coverage_id=="final" else "_"+coverage_id
    final=ROOT/f"verification/sprint8_packaging{coverage_suffix}.json"
    demo_report=ROOT/f"verification/sprint8_demo{suffix}.json"
    sources={p.relative_to(ROOT/"src").as_posix():p for p in (ROOT/"src/cryptocore").rglob("*.py")}
    def run(command,record,cwd=None,capture=True):
        env=os.environ.copy();env.pop("PYTHONPATH",None);env["PYTHONNOUSERSITE"]="1"
        command=[str(v) for v in command]
        result=subprocess.run(command,cwd=cwd or work,env=env,capture_output=capture)
        record["commands"].append({"command":command,"cwd":str(cwd or work),"exit_code":result.returncode,
                                   "stdout":result.stdout.decode("utf-8","replace") if capture else "See test/coverage logs",
                                   "stderr":result.stderr.decode("utf-8","replace") if capture else "See test/coverage logs"})
        print(json.dumps({"command":command,"exit_code":result.returncode}),flush=True)
        if result.returncode: raise RuntimeError("Wheel verification command failed")
        return result
    if args.prepare:
        if work.exists() or prepared.exists(): raise FileExistsError("Preserve prepared wheel run")
        work.mkdir(parents=True);wheels=work/"wheels";wheels.mkdir()
        record={"started_utc":datetime.now(timezone.utc).isoformat(),"status":"FAILED","commands":[]}
        try:
            run([sys.executable,"-m","pip","wheel","--no-index","--no-build-isolation","--no-deps",ROOT,"--wheel-dir",wheels],record)
            wheel=next(wheels.glob("cryptocore-*.whl"))
            with zipfile.ZipFile(wheel) as archive:
                if len([n for n in archive.namelist() if n.endswith('.py')])!=len(sources): raise RuntimeError("Unexpected wheel sources")
                if any(n.startswith(("tests/","tools/","verification/","artifacts/",".venv/")) for n in archive.namelist()): raise RuntimeError("Unwanted wheel data")
                for name,path in sources.items():
                    if archive.read(name)!=path.read_bytes(): raise RuntimeError("Wheel differs from source: "+name)
                record["wheel_entries"]=archive.namelist()
            environment=work/"venv";venv.EnvBuilder(with_pip=True).create(environment)
            python=environment/"Scripts/python.exe";cli=environment/"Scripts/cryptocore.exe"
            dependency=ROOT/"artifacts/stage1_audit/wheels/pycryptodome-4.3.0-cp39-abi3-win_amd64.whl"
            coverage=ROOT/"artifacts/sprint8/toolchain/coverage-7.18.0-cp314-cp314-win_amd64.whl"
            run([python,"-m","pip","install","--no-index","--no-deps",dependency,coverage,wheel],record)
            run([python,"-m","pip","check"],record)
            record["environment_packages"]=json.loads(run([python,"-m","pip","list","--format=json"],record).stdout)
            foreign=work/"foreign_cwd";foreign.mkdir()
            smoke=work/"check_installed.py"
            smoke.write_text('''import hashlib,importlib,importlib.metadata,json,pathlib,sys
import cryptocore
root=pathlib.Path(sys.argv[1]).resolve(); prefix=pathlib.Path(sys.prefix).resolve()
assert pathlib.Path(cryptocore.__file__).resolve().is_relative_to(prefix)
assert not any(pathlib.Path(p).resolve()==root/'src' for p in sys.path if p)
assert cryptocore.__version__==importlib.metadata.version('cryptocore')=='1.0.0'
inventory=json.loads((root/'verification/sprint8_api_inventory.json').read_text())
for item in inventory['modules']:
 module=importlib.import_module(item['module'])
 assert pathlib.Path(module.__file__).resolve().is_relative_to(prefix)
from cryptocore.kdf import pbkdf2_hmac_sha256
assert pbkdf2_hmac_sha256(b'installed',b'salt',2,33)==hashlib.pbkdf2_hmac('sha256',b'installed',b'salt',2,33)
print(json.dumps({'package':cryptocore.__file__,'modules_imported':len(inventory['modules']),'version':cryptocore.__version__,'cwd':str(pathlib.Path.cwd()),'src_not_in_sys_path':True}))
''',encoding="utf-8")
            record["api"]=json.loads(run([python,smoke,ROOT],record,cwd=foreign).stdout)
            for command in ([cli,"--help"],[cli,"dgst","--help"],[cli,"derive","--help"]): run(command,record,cwd=foreign)
            demo_dir=work/"demo"
            run([python,"-B",ROOT/"docs/examples/demo.py","--cli",cli,"--work-dir",demo_dir],record,cwd=foreign)
            save(demo_report,json.loads((demo_dir/"demo_results.json").read_text()))
            record.update(status="PREPARED",wheel=str(wheel.relative_to(ROOT)),wheel_sha256=hashlib.sha256(wheel.read_bytes()).hexdigest(),wheel_bytes=wheel.stat().st_size,
                          python=str(python),cli=str(cli),source_files_match=len(sources),source_sha256={name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in sources.items()},demo_report=str(demo_report.relative_to(ROOT)),
                          scope="Installed wheel/API/CLI/demo verified; full final covered regression is a separate finish phase")
        except BaseException as error:
            record["error"]=str(error);raise
        finally:
            record["finished_utc"]=datetime.now(timezone.utc).isoformat();save(prepared,record)
    else:
        if final.exists(): raise FileExistsError("Preserve final packaging report")
        record=json.loads(prepared.read_text());record["finish_started_utc"]=datetime.now(timezone.utc).isoformat()
        if record["status"]!="PREPARED": raise RuntimeError("Successful preparation required")
        if any(hashlib.sha256(path.read_bytes()).hexdigest()!=record["source_sha256"][name] for name,path in sources.items()): raise RuntimeError("Sources changed after wheel preparation")
        record["status"]="FAILED"
        try:
            run([sys.executable,"-B",ROOT/"tools/run_coverage_sprint8.py","--run-id",coverage_id,"--python",record["python"]],record,cwd=ROOT,capture=False)
            tests=json.loads((ROOT/f"verification/sprint8_tests_{coverage_id}.json").read_text())
            previous=json.loads((ROOT/"verification/sprint7_wheel_tests.json").read_text())
            if not tests["complete"] or not set(previous["passed_ids"])<=set(tests["passed_ids"]): raise RuntimeError("Previous regression not retained")
            record.update(status="PASSED",full_regression={k:tests[k] for k in ("tests_run","passed","failures","errors","skipped","elapsed_seconds")},previous_151_passed=True)
        except BaseException as error:
            record["error"]=str(error);raise
        finally:
            record["finished_utc"]=datetime.now(timezone.utc).isoformat();save(final,record)
    print(json.dumps({k:v for k,v in record.items() if k not in ("commands","source_sha256","wheel_entries")}),flush=True)


if __name__=="__main__": main()
