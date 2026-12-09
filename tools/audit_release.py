"""Audit the actual 1.0.0 wheel run, retained originals and publication copies.

No cryptographic computation is replaced or fabricated by this reporting tool.
Long historical resource runs are validated through unchanged dependency hashes.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tomllib

from publish_evidence import anonymize, digest, normalize

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))


def save(name, value):
    with (ROOT / name).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=True, indent=2)
        stream.write("\n")


def rows(text):
    return [parts for line in text.splitlines()
            if (parts := [p.strip() for p in re.split(r"(?<!\\)\|", line)[1:-1]])
            and re.fullmatch(r"S[1-8]-[A-Z]+-\d+", parts[0])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    tests = read("verification/sprint8_tests_release_v1.json")
    coverage = read("verification/sprint8_coverage_release_v1.json")
    package = read("verification/sprint8_packaging_release_v1.json")
    previous = read("verification/sprint8_tests_final.json")
    base = read("verification/sprint8_baseline.json")
    export = read("verification/release_v1_publication_manifest.json")
    originals = read("artifacts/release_v1/originals/manifest.json")
    assert tests["complete"] and tests["tests_run"] == tests["passed"]
    assert tests["failures"] == tests["errors"] == tests["skipped"] == 0
    assert set(previous["passed_ids"]) <= set(tests["passed_ids"])
    assert coverage["status"] == package["status"] == "PASSED"
    totals = coverage["totals"]
    assert coverage["runtime_modules"] == package["source_files_match"] == 35
    assert totals["excluded_lines"] == 0
    assert totals["covered_lines"] * 10 > totals["num_statements"] * 9
    assert totals["covered_branches"] * 10 > totals["num_branches"] * 9
    assert tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"] == "1.0.0"
    assert package["api"]["version"] == "1.0.0" and package["api"]["src_not_in_sys_path"]
    assert digest((ROOT / package["wheel"]).read_bytes()) == package["wheel_sha256"]
    assert all(digest((ROOT / "src" / n).read_bytes()) == h for n, h in package["source_sha256"].items())
    assert all(digest((ROOT / n).read_bytes()) == h for n, h in tests["source_sha256"].items())
    assert tests["metrics"]["s8_documented_demo"]["status"] == "PASSED"
    for entry in originals["files"].values():
        assert "sha256" in entry
    assert all(digest((ROOT / "artifacts/release_v1/originals/workspace" / n).read_bytes()) == e["sha256"] for n, e in originals["files"].items())
    assert len(base["untracked"]) == 68
    assert all(digest((ROOT / n).read_bytes()) == base["sha256"][n] for n in base["untracked"])
    requirements = {n: h for n, h in base["sha256"].items() if n.startswith("requirements/")}
    assert len(requirements) == 9
    assert all(digest((ROOT / n).read_bytes()) == h for n, h in requirements.items())
    # Relative to the accepted S8 code, only the public version literal changes.
    before = ROOT / "artifacts/release_v1/originals/workspace/src/cryptocore"
    for path in (ROOT / "src/cryptocore").rglob("*.py"):
        data = path.read_bytes()
        if path.name == "__init__.py" and path.parent.name == "cryptocore":
            data = data.replace(b'__version__ = "1.0.0"', b'__version__ = "0.3.0"')
        assert data == (before / path.relative_to(ROOT / "src/cryptocore")).read_bytes(), str(path)
    for name, entry in export["files"].items():
        raw = (ROOT / entry["local_original"]).read_bytes()
        public = (ROOT / name).read_bytes()
        assert digest(raw) == entry["original_sha256"] and digest(public) == entry["published_sha256"], name
        if name.endswith(".json"):
            assert anonymize(json.loads(raw.decode("utf-8-sig")), []) == json.loads(public.decode("utf-8-sig")), name
        elif "publication_prefix_bytes" in entry:
            body = public[entry["publication_prefix_bytes"]:]
            assert digest(body) == entry["anonymized_body_sha256"]
            assert body.decode("utf-8") == normalize(raw.decode("utf-8-sig"))
        else:
            assert public.decode("utf-8") == normalize(raw.decode("utf-8-sig")), name
    current = rows((ROOT / "REQUIREMENTS_MATRIX.md").read_text(encoding="utf-8"))
    old = rows(subprocess.check_output(["git", "show", base["head"] + ":REQUIREMENTS_MATRIX.md"], cwd=ROOT).decode("utf-8"))
    assert len(current) == len(old) == 199 and [r[:5] for r in current] == [r[:5] for r in old]
    assert Counter(r[2] for r in current) == {"Must": 172, "Should": 20, "Could": 7}
    accepted = read("verification/sprint8_all_requirements.json")
    assert all(set(r["passed_test_ids"]) <= set(tests["passed_ids"]) for r in accepted["requirements"])
    for row in accepted["requirements"]:
        row["release_verification"] = {"evidence": ["verification/sprint8_tests_release_v1.json", "verification/sprint8_packaging_release_v1.json", "verification/release_v1_acceptance.json"],
                                       "basis": "Original algorithms/API/formats retained; old test IDs passed on installed 1.0.0; historical resource evidence and original/public SHA verified separately"}
    record = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "status": "PASSED_UNDER_APPROVED_CONTRACTS", "version": "1.0.0",
              "counts": accepted["counts"], "requirements": 199, "runtime_modules": 35,
              "regression": {k: tests[k] for k in ("tests_run", "passed", "failures", "errors", "skipped", "elapsed_seconds")},
              "line_percent": coverage["line_percent"], "branch_percent": coverage["branch_percent"], "coverage_totals": totals,
              "wheel": package["wheel"], "wheel_sha256": package["wheel_sha256"], "wheel_bytes": package["wheel_bytes"],
              "preserved_initial_files": len(originals["files"]), "original_manifest_sha256": digest((ROOT / "artifacts/release_v1/originals/manifest.json").read_bytes()),
              "preserved_legacy_untracked": 68, "requirements_documents_unchanged": requirements,
              "anonymized_files": len(export["files"]), "only_version_literal_changed_since_accepted_s8": True,
              "source_manifest_all_match": True, "all_prior_166_test_ids_passed": True,
              "historical_heavy_runs_repeated": False, "contracts": ["SPRINT6_CONTRACTS.md", "SPRINT7_CONTRACTS.md", "SPRINT8_CONTRACTS.md"],
              "privacy_provenance": "verification/release_v1_publication_manifest.json", "public_version_test": "tests.unit.test_release.ReleaseTests.test_package_and_build_versions_agree"}
    assert record["counts"] == {"Must": {"total": 172, "passed": 172}, "Should": {"total": 20, "passed": 20}, "Could": {"total": 7, "passed": 1}}
    if not args.check_only:
        save("verification/release_v1_requirements.json", {"version": "1.0.0", "counts": accepted["counts"], "requirements": accepted["requirements"]})
        save("verification/release_v1_acceptance.json", record)
    print(json.dumps({k: record[k] for k in ("status", "version", "counts", "regression", "line_percent", "branch_percent", "anonymized_files")}))


if __name__ == "__main__":
    main()
