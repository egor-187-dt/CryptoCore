"""Read-only final acceptance checks; append new evidence, never rewrite old results.

Run after the installed-wheel covered regression and final documentation review.
The source, test and tool manifest from that regression must still match.
"""
import argparse
import ast
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))


def sha(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()


def save(name, data):
    with (ROOT / name).open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def rows(text):
    result = []
    for line in text.splitlines():
        fields = [field.strip() for field in re.split(r"(?<!\\)\|", line)[1:-1]]
        if fields and re.fullmatch(r"S[1-8]-[A-Z]+-\d+", fields[0]):
            if len(fields) != 7:
                raise ValueError("Bad matrix row: " + fields[0])
            result.append(fields)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", default="final")
    args = parser.parse_args()
    if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.run_id) is None:
        parser.error("Invalid run ID")
    suffix = "" if args.run_id == "final" else "_" + args.run_id
    base = read("verification/sprint8_baseline.json")
    tests = read("verification/sprint8_tests_final.json")
    coverage = read("verification/sprint8_coverage_final.json")
    package = read("verification/sprint8_packaging.json")
    benchmark = read("verification/sprint8_benchmark_final.json")
    previous = read("verification/sprint7_wheel_tests.json")
    assert tests["complete"] and tests["passed"] == tests["tests_run"]
    assert tests["failures"] == tests["errors"] == tests["skipped"] == 0
    assert set(previous["passed_ids"]) <= set(tests["passed_ids"])
    assert len(previous["passed_ids"]) == 151
    assert coverage["status"] == package["status"] == benchmark["status"] == "PASSED"
    assert coverage["runtime_modules"] == 35
    totals = coverage["totals"]
    assert totals["covered_lines"] * 10 > totals["num_statements"] * 9
    assert totals["covered_branches"] * 10 > totals["num_branches"] * 9
    assert totals["excluded_lines"] == 0
    manifest = tests["source_sha256"]
    manifest_changes = {name: {"recorded": expected, "current": sha(name)}
                        for name, expected in manifest.items() if sha(name) != expected}
    if manifest_changes:
        correction = read("verification/sprint8_audit_tool_correction.json")
        assert manifest_changes == correction["manifest_changes"]
        assert set(manifest_changes) == {"tools/audit_final.py"}
        # This reporter is not executed by the crypto regression. Its AST
        # import classifier was corrected after that unchanged measured run.
        assert correction["runtime_and_test_sources_unchanged"] is True
    changed_runtime = {"src/cryptocore/file_io.py", "src/cryptocore/cli.py", "src/cryptocore/dgst.py"}
    protected = {name: expected for name, expected in base["sha256"].items()
                 if name.startswith(("requirements/", "verification/", "src/")) and name not in changed_runtime}
    assert all(sha(name) == expected for name, expected in protected.items())
    assert len(base["untracked"]) == 68
    assert all(sha(name) == base["sha256"][name] for name in base["untracked"])
    assert all(sha("src/" + name) == value for name, value in package["source_sha256"].items())
    demo = read(package["demo_report"])
    assert demo["status"] == "PASSED" and len(demo["modes"]) == 6
    current = rows((ROOT / "REQUIREMENTS_MATRIX.md").read_text(encoding="utf-8"))
    original = subprocess.check_output(["git", "show", base["head"] + ":REQUIREMENTS_MATRIX.md"], cwd=ROOT).decode("utf-8")
    accepted = rows(original)
    assert len(current) == len(accepted) == 199
    assert [r[:5] for r in current] == [r[:5] for r in accepted]
    assert Counter(r[2] for r in current) == {"Must": 172, "Should": 20, "Could": 7}
    runtime = sorted((ROOT / "src/cryptocore").rglob("*.py"))
    assert len(runtime) == 35
    imports = []
    forbidden = []
    for path in runtime:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        assert ast.get_docstring(tree), str(path)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [v.name for v in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
                if node.level == 0 and node.module == "hmac":
                    assert [v.name for v in node.names] == ["compare_digest"]
            else:
                continue
            imports.extend({"file": path.relative_to(ROOT).as_posix(), "module": name} for name in names)
            forbidden.extend(name for name in names if name.startswith(("hashlib", "cryptography", "subprocess", "random")))
            if any(name.startswith("Crypto") for name in names):
                assert path.name == "aes.py" and names == ["Crypto.Cipher"]
    assert not forbidden
    assert len(benchmark["aes"]) == 18 and len(benchmark["hashes"]) == 6
    assert all(row["all_match"] for row in benchmark["hashes"])
    assert all(row["independent_ciphertext_match"] and row["roundtrip"] for row in benchmark["aes"])
    timestamp = datetime.now(timezone.utc).isoformat()
    preservation = {"timestamp_utc": timestamp, "status": "PASSED", "baseline": "verification/sprint8_baseline.json",
                    "protected_hashes": protected, "protected_count": len(protected), "legacy_untracked": base["untracked"],
                    "legacy_untracked_count": 68, "previous_151_ids_all_passed": True,
                    "final_source_manifest_files": len(manifest), "runtime_and_test_source_manifest_all_match": True,
                    "post_regression_reporter_only_changes": manifest_changes,
                    "runtime_changed_only": sorted(changed_runtime),
                    "semantic_change_proof": "tests.integration.test_s8_documentation.FinalDocumentationTests.test_original_requirements_prior_151_ids_and_68_results_preserved",
                    "old_tests_changed_only": ["tests/integration/test_s5_evidence.py", "tests/integration/test_s6_evidence.py", "tests/integration/test_s7_evidence.py"],
                    "old_test_change_reason": "Preserve original pre-change fingerprints; explicitly allow unrelated checked-write/parser changes. Actual cryptographic/resource dependencies remain byte-identical; AST and new regression verify the changes."}
    document_names = ["docs/API.md", "docs/USERGUIDE.md", "docs/DEVELOPMENT.md", "DEMO_GUIDE.md", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md", "SPRINT8_CONTRACTS.md"]
    for name in document_names:
        assert (ROOT / name).stat().st_size > 100
        # Validate actual local file links; heading anchors and web URLs are separate.
        for target in re.findall(r"\]\(([^)]+)\)", (ROOT / name).read_text(encoding="utf-8")):
            if "://" in target or target.startswith("#"):
                continue
            target = target.split("#", 1)[0]
            assert (ROOT / name).parent.joinpath(target).exists(), (name, target)
    documentation = {"timestamp_utc": timestamp, "status": "PASSED", "files_sha256": {n: sha(n) for n in document_names},
                     "inventory": "verification/sprint8_api_inventory.json", "modules": 35, "module_docstrings": 35,
                     "api_examples_executed": tests["metrics"]["s8_executed_api_examples"], "demo_report": package["demo_report"],
                     "diagram": "docs/API.md#зависимости", "api_review": "All public signatures, parameters/units/limits, results, failures, examples and security notes reviewed in docs/API.md; common contracts explicitly shared by mode/hash classes.",
                     "platform_scope": "Windows 11/Python 3.14.0 tested. Linux/macOS installation instructions supplied, not executed or claimed tested.",
                     "compatibility": "AES128 only; optional CMAC absent; GCM actual module modes.gcm, accepted C18/C19/C25 explicit."}
    findings = [{"id": "S8-IO-01", "state": "FIXED", "before": "verification/sprint8_short_write_before.json", "after": "verification/sprint8_io_fix.json",
                 "description": "Ignored short writes could publish a truncated AES output. Header/body/final writes now checked before atomic publication.",
                 "final_test": "tests.integration.test_s8_security.FinalIOTests.test_short_header_body_and_final_writes_preserve_output"},
                {"id": "S8-CLI-01", "state": "FIXED", "before": "verification/sprint8_parser_before.json", "after": "verification/sprint8_parser_fix.json",
                 "description": "Argument parser could echo a secret supplied as an invalid/unknown argument. Diagnostic sanitization retains argument names but removes values.",
                 "final_test": "tests.integration.test_s8_security.FinalIOTests.test_invalid_parser_arguments_do_not_echo_secret_key_values"}]
    assert all(f["final_test"] in tests["passed_ids"] for f in findings)
    retained = ["verification/nist_sts_results.json", "verification/stage2_large_sha256.json", "verification/stage2_large_sha3-256.json",
                "verification/sprint5_memory.json", "verification/sprint6_memory_full.json"]
    assert all(read(n)["status"] == "PASSED" for n in retained)
    security = {"timestamp_utc": timestamp, "status": "PASSED_WITH_DOCUMENTED_LIMITATIONS", "findings": findings,
                "runtime_imports": imports, "forbidden_ready_crypto_imports": forbidden,
                "reviewed": ["key and IV/nonce sizes; GCM inc32/block limits; PKCS#7; compare_digest in HMAC/GCM/EtM; authentication before plaintext; immutable ciphertext snapshot; atomic file publication; failure cleanup; counter guards; UTF8/strict hex; no hard-coded runtime secret; no fallback RNG"],
                "retained_heavy_evidence": [{"file": n, "sha256": sha(n), "scope": "Historical real run, evidence and unchanged computation dependencies revalidated; not rerun in Sprint 8"} for n in retained],
                "limitations": ["Educational internal review, not certification or independent professional audit", "No proof of whole-Python constant time or guaranteed immutable secret erasure", "CLI argv/history and mandated key stdout expose secrets", "GCM random nonce collisions are possible; no persistent nonce ledger or replay protection", "EtM with valid Km but wrong Ke is not key committing; accepted C18 differs from literal C||AAD", "One-shot convenience APIs retain complete data; streaming APIs required for bounded input memory", "Privileged OS actors, crash/power-loss guarantees, disk erasure and cross-platform execution not established", "RFC7914 replaces incompatible RFC6070 under accepted C19; C25 is line/branch rather than all paths"]}
    old_records = {}
    old_files = ["verification/stage1_requirements_recheck.json"] + [f"verification/sprint{s}_requirements.json" for s in range(4, 8)]
    for name in old_files:
        for row in read(name)["requirements"]:
            old_records[row["id"]] = (name, row)
    old_should = read("verification/stage1_should_recheck.json")["checks"]
    old_records["S4-CLI-5"] = ("verification/sprint4_requirements.json", {
        "implemented": "Atomic UTF8/LF digest records via --output, no stdout on success; filesystem failures preserve files",
        "tests": ["tests.integration.test_s4_dgst.DigestCLITests.test_actual_cli_stdout_output_binary_and_empty",
                  "tests.integration.test_s4_dgst.DigestCLITests.test_output_failures_and_aliases_preserve_files"]})
    old_records["S4-TEST-5"] = ("verification/sprint4_requirements.json", {
        "implemented": "One-bit input change for SHA256 and SHA3-256; distances measured against independently confirmed digests",
        "tests": ["tests.integration.test_s4_evidence.HashEvidenceTests.test_one_bit_avalanche"]})
    plan = {r["id"]: r for r in read("verification/sprint8_plan.json")["requirements"]}
    assert len(plan) == 30
    s8_evidence = {"STR": "verification/sprint8_preservation" + suffix + ".json", "TEST": "verification/sprint8_tests_final.json",
                   "DOC": "verification/sprint8_documentation" + suffix + ".json", "UG": "verification/sprint8_documentation" + suffix + ".json",
                   "QA": "verification/sprint8_security_audit" + suffix + ".json"}
    specific = {"S8-TEST-1": "verification/sprint8_coverage_final.json", "S8-TEST-5": "verification/sprint8_benchmark_final.json", "S8-TEST-7": "verification/sprint8_security_audit" + suffix + ".json"}
    records = []
    for fields in current:
        ident, source, priority, behavior, group, old_status, old_proof = fields
        record = {"id": ident, "source": f"requirements/sprints/m{ident[1]}.md", "source_id_line": source, "priority": priority,
                  "original_behavior_and_subitems": behavior, "status": "NOT_VERIFIED", "implementation": "", "evidence": [], "passed_test_ids": []}
        if ident in plan:
            planned = plan[ident]
            kind = ident.split("-")[1]
            record.update(status="PASSED", implementation=planned["planned_changes"], verification_and_acceptance=planned["verification_and_acceptance"],
                          evidence=[specific.get(ident, s8_evidence[kind]), "verification/sprint8_tests_final.json"],
                          passed_test_ids=[t for t in tests["passed_ids"] if ".test_s8_" in t])
        elif ident == "S4-TEST-6":
            record.update(status="PASSED", implementation="Actual own SHA256/SHA3-256 vs sha256sum/original sha3sum at 4096, 65536 and 1048576 bytes; no algorithm changes", evidence=["verification/sprint8_benchmark_final.json"])
        elif priority != "Could":
            assert old_status == "PASSED", (ident, old_status)
            name, old = old_records.get(ident, ("verification/stage1_should_recheck.json", {}))
            test_ids = old.get("test_ids", old.get("tested_by", old.get("tests", old_should.get(ident, []))))
            for item in old.get("evidence", []):
                if isinstance(item, dict) and item.get("test_id"):
                    test_ids.append(item["test_id"])
            assert set(test_ids) <= set(tests["passed_ids"]), ident
            record.update(status="PASSED", implementation=old.get("implemented", old.get("behavior", behavior)),
                          evidence=[name, "verification/sprint8_tests_final.json", "verification/sprint8_preservation" + suffix + ".json"],
                          passed_test_ids=test_ids, historical_evidence_retained=old.get("evidence", old_proof),
                          current_verification="Original computation/format preserved; prior requirement-specific tests passed again. Historical heavy evidence is validated, not represented as a new run.")
        else:
            record.update(implementation="Optional feature/alternative not selected; no claim of completion", evidence=["SPRINT8_CONTRACTS.md"], reason=old_proof)
        records.append(record)
    counts = {priority: {"total": sum(r["priority"] == priority for r in records), "passed": sum(r["priority"] == priority and r["status"] == "PASSED" for r in records)} for priority in ("Must", "Should", "Could")}
    assert counts == {"Must": {"total": 172, "passed": 172}, "Should": {"total": 20, "passed": 20}, "Could": {"total": 7, "passed": 1}}
    all_requirements = {"timestamp_utc": timestamp, "status": "PASSED_UNDER_APPROVED_CONTRACTS", "counts": counts,
                        "basis": ["SPRINT6_CONTRACTS.md", "SPRINT7_CONTRACTS.md", "SPRINT8_CONTRACTS.md"], "requirements": records}
    s8 = {"timestamp_utc": timestamp, "status": "PASSED_UNDER_APPROVED_CONTRACTS", "must": "24/24", "should": "6/6",
          "requirements": [r for r in records if r["id"].startswith("S8-")], "originals_unmodified": True}
    for stem, data in [("preservation", preservation), ("documentation", documentation), ("security_audit", security), ("all_requirements", all_requirements), ("requirements", s8)]:
        save(f"verification/sprint8_{stem}{suffix}.json", data)
    print(json.dumps({"status": all_requirements["status"], "counts": counts, "tests": tests["tests_run"], "coverage_lines": coverage["line_percent"], "coverage_branches": coverage["branch_percent"]}))


if __name__ == "__main__":
    main()
