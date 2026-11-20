"""Trace m4 Must to actual fresh regression, wheel, external and large-file evidence."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regression", default="verification/sprint4_final_wheel_tests.json")
    parser.add_argument("--output", type=Path, default=ROOT / "verification/sprint4_requirements.json")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Audit exists; choose another --output to preserve prior evidence")
    regression = load(args.regression)
    passed = set(regression["passed_ids"])
    baseline = load("verification/stage2_baseline.json")
    wheel = load("verification/sprint4_final_packaging.json")
    external = load("verification/sprint4_system_compatibility_final.json")
    toolchain = load("verification/sprint4_sha3sum_toolchain.json")
    large = {name: load(f"verification/stage2_large_{name}.json") for name in ("sha256", "sha3-256")}
    fingerprint = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in (ROOT / "src/cryptocore/hash").glob("*.py")}
    large_ok = all(r["status"] == "PASSED" and r["exit_code"] == 0
                   and r["bytes_processed"] == r["input_bytes"] == 1000000001
                   and r["digest"] == r["hashlib_digest"] and r["source_sha256"] == fingerprint
                   for r in large.values())
    large_ok = large_ok and (datetime.fromisoformat(large["sha3-256"]["finished_utc"]) <=
                             datetime.fromisoformat(large["sha256"]["started_utc"]))
    memory_ok = large_ok and all(r["over_limit_allocation_denied"]
                   and r["windows_job"]["process_memory_limit"] == r["process_memory_limit_bytes"] < r["bytes_processed"]
                   and r["windows_job"]["peak_process_commit_bytes"] <= r["process_memory_limit_bytes"]
                   and r["peak_working_set_bytes"] <= r["process_memory_limit_bytes"]
                   for r in large.values())
    regression_ok = regression["complete"] and regression["failures"] == regression["errors"] == regression["skipped"] == 0
    rows = []
    cli = "tests.integration.test_s4_dgst.DigestCLITests."
    hashes = {"sha256": "tests.unit.test_s4_sha256.SHA256Tests.",
              "sha3": "tests.unit.test_s4_sha3.SHA3Tests."}
    common = [args.regression]

    def add(identifier, implementation, tests=(), condition=True, evidence=()):
        missing = [name for name in tests if name not in passed]
        rows.append({"id": identifier, "priority": "Must", "implemented": implementation,
                     "status": "PASSED" if regression_ok and condition and not missing else "NOT_VERIFIED",
                     "tested_by": list(tests), "missing_test_ids": missing,
                     "evidence": common + list(evidence)})

    add("S4-STR-1", "Inherited Git, README, packaging, structure and prior sprint functionality",
        condition=set(baseline["passed_ids"]) <= passed)
    add("S4-STR-2", "src/cryptocore/hash; own SHA256/SHA3_256 and generated Python rounds",
        condition=all((ROOT/f"src/cryptocore/hash/{name}.py").is_file() for name in ("sha256","sha3_256","_sha256","_keccak")))
    add("S4-STR-3", "README documents dgst, files, both algorithms and security properties",
        ["tests.integration.test_s1_cli_io.PackagingTests.test_git_packaging_and_readme",cli+"test_actual_cli_stdout_output_binary_and_empty"],
        evidence=["README.md"])
    add("S4-STR-4", "Setuptools includes all new modules; actual isolated wheel installation",
        condition=wheel["status"] == "PASSED" and wheel["required_sources_match"],
        evidence=["verification/sprint4_final_packaging.json"])
    add("S4-CLI-1", "Installed console entry point dispatches dgst", [cli+"test_actual_cli_stdout_output_binary_and_empty"])
    add("S4-CLI-2", "sha256/sha3-256, required input, explicit output and stdin", [cli+"test_invalid_cli_and_forbidden_encryption_flags",cli+"test_stdin_both_algorithms"])
    add("S4-CLI-3", "Ordinary dgst rejects key/mode/iv/encrypt/decrypt", [cli+"test_invalid_cli_and_forbidden_encryption_flags"])
    add("S4-CLI-4", "Lowercase digest, two spaces, original path, LF", [cli+"test_actual_cli_stdout_output_binary_and_empty"])
    add("S4-HASH-1", "Own FIPS 180-4, IV/K, message schedule, 64 rounds, 64-bit length and padding",
        [hashes["sha256"]+"test_nist_all_short_and_long_messages",hashes["sha256"]+"test_nist_monte_carlo",hashes["sha256"]+"test_boundaries_chunks_copy_and_repeat_digest"])
    add("S4-HASH-2", "Own FIPS 202, 1600-bit sponge, rate 1088/capacity 512, 24 rounds and SHA3 suffix",
        [hashes["sha3"]+"test_nist_all_short_and_long_messages",hashes["sha3"]+"test_nist_monte_carlo",hashes["sha3"]+"test_rate_boundaries_and_digest_snapshots"])
    large_evidence=[f"verification/stage2_large_{name}.json" for name in large]
    add("S4-HASH-4", "Empty inputs through complete files of 1000000001 bytes", condition=large_ok, evidence=large_evidence)
    add("S4-HASH-5", "Bounded state/tail and file reads; measured full-run working set", condition=memory_ok, evidence=large_evidence)
    add("S4-HASH-6", "Exactly 64 lowercase hex digits", [hashes["sha256"]+"test_types_length_limit_and_bounded_tail",hashes["sha3"]+"test_types_state_and_domain_separation"])
    add("S4-IO-1", "Binary file/stdin reads", [cli+"test_actual_cli_stdout_output_binary_and_empty",cli+"test_stdin_both_algorithms"])
    add("S4-IO-2", "65536-byte reads under a proven 96 MiB per-process limit",
        [cli+"test_stream_reads_are_bounded_and_partial_read_error"],condition=memory_ok,evidence=large_evidence)
    add("S4-IO-3", "Identical output-file and stdout bytes", [cli+"test_actual_cli_stdout_output_binary_and_empty"])
    add("S4-IO-4", "Filesystem/partial-write/replace errors, Windows locks, alias protection and output preservation",
        [cli+"test_read_errors_preserve_output_and_do_not_publish_digest",cli+"test_output_failures_and_aliases_preserve_files",cli+"test_windows_locked_digest_files"])
    metrics = regression["metrics"]
    add("S4-TEST-1", "All selected original NIST byte-oriented ShortMsg/LongMsg/Monte Carlo response files",
        condition=metrics["nist_sha256_short_long_vectors"]==129 and metrics["nist_sha3_256_short_long_vectors"]==237
                  and metrics["nist_sha256_monte_outer_rounds"]==metrics["nist_sha3_256_monte_outer_rounds"]==100,
        evidence=["tests/vectors/nist/SOURCES.json"])
    add("S4-TEST-2", "Empty SHA-256/SHA3-256 inputs through API and CLI",[cli+"test_actual_cli_stdout_output_binary_and_empty"])
    add("S4-TEST-3", "Real sha256sum and original sha3sum, native binary/text output adaptation",
        ["tests.integration.test_s4_dgst.HashSystemCompatibilityTests.test_real_sha256sum",
         "tests.integration.test_s4_dgst.HashSystemCompatibilityTests.test_real_sha3sum"],
        condition=external["status"]==external["literal_sha3sum_status"]=="PASSED" and toolchain["actual_sha256"]==toolchain["official_sha256"],
        evidence=["verification/sprint4_system_compatibility_final.json","verification/sprint4_sha3sum_toolchain.json"])
    add("S4-TEST-4", "Sequential full SHA3-256 then SHA-256 on the shared minimum >1 GB file",
        ["tests.integration.test_s4_evidence.HashEvidenceTests.test_completed_large_hash_runs"],condition=large_ok,evidence=large_evidence)
    source_ids = [line.split("|")[1].strip() for line in (ROOT/"REQUIREMENTS_MATRIX.md").read_text(encoding="utf-8").splitlines()
                  if line.startswith("| S4-") and line.split("|")[3].strip()=="Must"]
    if set(source_ids)!={r["id"] for r in rows} or len(rows)!=21:
        raise RuntimeError("Audit does not cover exactly the 21 source Must IDs")
    record={"timestamp_utc":datetime.now(timezone.utc).isoformat(),"counts":dict(Counter(r["status"] for r in rows)),
            "regression":args.regression,"requirements":rows,"ready":all(r["status"]=="PASSED" for r in rows),
            "sprint5_started":(ROOT/"src/cryptocore/mac").exists(),"source_sha256":fingerprint}
    args.output.write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in record.items() if k not in ("requirements","source_sha256")},indent=2))
    if not record["ready"]:
        raise SystemExit(2)


if __name__=="__main__":
    main()
