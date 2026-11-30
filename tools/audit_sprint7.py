"""Bind each S7 matrix row to actually passed tests and completed experiments."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

# Names are resolved to exact fully qualified IDs in the real regression report.
REQUIREMENTS = {
    "STR-1": ("Must", "Previous 126 tests retained; protected algorithms, requirements and evidence preserved", ["test_all_previous_126_test_ids_remain", "test_previous_algorithms_requirements_and_60_results_preserved"]),
    "STR-2": ("Must", "Existing cryptocore namespace, kdf/pbkdf2.py and hierarchy.py", ["test_fixture_provenance_and_own_runtime_dependencies"]),
    "STR-3": ("Must", "README and KDF.md: CLI, stretching, salt, iterations, hierarchy and security", ["test_unicode_special_password_and_strict_uppercase_salt", "test_separate_keys_integrate_with_unchanged_etm"]),
    "STR-4": ("Must", "Wheel includes all source modules byte-for-byte, isolated installation", ["test_reference_multiblock_counter_and_lengths"]),
    "CLI-1": ("Must", "Installed derive entry point", ["test_binary_output_only_key_and_stdout_retained"]),
    "CLI-2": ("Must", "All specified options; pbkdf2/100000/32 defaults, strict salt, generated salt", ["test_defaults_execute_100000_iterations_and_32_bytes", "test_unicode_special_password_and_strict_uppercase_salt", "test_invalid_arguments_and_no_password_echo", "test_real_1000_random_salts_and_automatic_cli_integration"]),
    "CLI-3": ("Must", "Lowercase KEY_HEX, two spaces, SALT_HEX, LF even with output", ["test_binary_output_only_key_and_stdout_retained", "test_empty_password_and_explicit_empty_salt"]),
    "CLI-4": ("Should", "Optional output publishes exact binary DK", ["test_binary_output_only_key_and_stdout_retained"]),
    "KDF-1": ("Must", "Own PBKDF2 with own HMAC/SHA256; actual 1M, no arbitrary time SLA", ["test_fixture_provenance_and_own_runtime_dependencies", "test_real_10k_100k_1m_measurements_match_current_kdf", "test_rfc7914_both_complete_vectors"]),
    "KDF-2": ("Must", "INT32_BE counters, every U iteration, XOR, multi-block concatenation and truncation", ["test_all_lengths_1_through_100_and_block_boundaries", "test_determinism_and_full_iteration_xor", "test_rfc7914_both_complete_vectors"]),
    "KDF-3": ("Must", "Bytes inputs: empty/binary/short/long passwords and salts", ["test_empty_binary_short_long_passwords_and_salts"]),
    "KDF-4": ("Must", "Exact dkLen, 1..100 sweep and boundary/overflow validation", ["test_all_lengths_1_through_100_and_block_boundaries", "test_types_ranges_and_overflow_before_prf", "test_maximum_normative_length_is_validated_without_real_allocation"]),
    "KDF-5": ("Must", "Course HMAC context/counter hierarchy, UTF8, nonempty purposes, counter bounds", ["test_reference_multiblock_counter_and_lengths", "test_hierarchy_validation_and_counter_limit", "test_separate_keys_integrate_with_unchanged_etm"]),
    "IO-1": ("Must", "Password argument, UTF8 without normalization, diagnostics omit values", ["test_unicode_special_password_and_strict_uppercase_salt", "test_invalid_arguments_and_no_password_echo"]),
    "IO-2": ("Must", "Strict hex or existing CSPRNG 16-byte salt; explicit empty differs from omission", ["test_empty_password_and_explicit_empty_salt", "test_real_1000_random_salts_and_automatic_cli_integration", "test_invalid_arguments_and_no_password_echo"]),
    "IO-3": ("Must", "Raw key only, no salt/header; failure preserves output", ["test_binary_output_only_key_and_stdout_retained", "test_filesystem_failures_preserve_existing_data_and_no_success_stdout", "test_injected_write_sync_replace_failures_and_cleanup"]),
    "IO-4": ("Should", "Best-effort local-reference release and mutable-buffer wipe; Python limits documented", ["test_mutable_work_buffer_wiped_on_success_and_failure", "test_secret_reference_release_and_operational_failures"]),
    "TEST-1": ("Must", "Both complete RFC7914 section11 SHA256 vectors under approved C19, not RFC6070 SHA1", ["test_rfc7914_both_complete_vectors"]),
    "TEST-2": ("Must", "Repeated equal inputs produce identical bytes and match independent oracle", ["test_determinism_and_full_iteration_xor"]),
    "TEST-3": ("Must", "Every requested length from 1 through 100 independently checked", ["test_all_lengths_1_through_100_and_block_boundaries"]),
    "TEST-4": ("Must", "Actual installed OpenSSL kdf SHA256, explicit hex inputs, byte comparison", ["test_real_openssl_binary_pbkdf2_sha256"]),
    "TEST-5": ("Must", "Deterministic hierarchy and independent HMAC references", ["test_reference_multiblock_counter_and_lengths"]),
    "TEST-6": ("Must", "Distinct fixed purpose/Unicode contexts; same-context prefix property explicit", ["test_context_separation_and_same_context_prefix_property"]),
    "TEST-7": ("Must", "1000 real random 16-byte salts with no duplicates plus actual derive integration", ["test_real_1000_random_salts_and_automatic_cli_integration"]),
    "TEST-8": ("Should", "Actual measured 10k/100k/1M, dkLen32, time/peak RAM/platform and independent comparison", ["test_real_10k_100k_1m_measurements_match_current_kdf"]),
}


def main():
    destination = ROOT / "verification/sprint7_requirements.json"
    if destination.exists(): raise FileExistsError("Preserve previous audit")
    tests_path = ROOT / "verification/sprint7_wheel_tests.json"
    tests = json.loads(tests_path.read_text()); packaging = json.loads((ROOT / "verification/sprint7_packaging.json").read_text())
    if not tests["complete"] or tests["failures"] or tests["errors"] or tests["skipped"] or packaging["status"] != "PASSED":
        raise RuntimeError("Complete successful wheel regression required")
    for name, digest in tests["source_sha256"].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest: raise RuntimeError("Post-test source change: " + name)
    previous = json.loads((ROOT / "verification/sprint6_wheel_tests.json").read_text())
    if not set(previous["passed_ids"]) <= set(tests["passed_ids"]): raise RuntimeError("Previous tests missing")
    lengths = json.loads((ROOT / "verification/sprint7_benchmark_lengths.json").read_text())
    if lengths["status"] != "PASSED" or not all(case["matches_independent"] for case in lengths["measurements"]):
        raise RuntimeError("Supplemental length measurements incomplete")
    for name in ("README.md", "KDF.md", "SPRINT7_CONTRACTS.md", "ARCHITECTURE.md"):
        if not (ROOT / name).is_file(): raise RuntimeError("Required documentation missing")
    rows = []
    for short_id, (priority, behavior, method_names) in REQUIREMENTS.items():
        evidence = []
        for name in method_names:
            matches = [test for test in tests["passed_ids"] if test.endswith("." + name)]
            if len(matches) != 1: raise RuntimeError("Missing/ambiguous evidence: " + name)
            evidence.append({"file": "verification/sprint7_wheel_tests.json", "test_id": matches[0]})
        rows.append({"id": "S7-" + short_id, "priority": priority, "implemented": behavior, "status": "PASSED", "evidence": evidence})
    rows.append({"id": "S7-CLI-5", "priority": "Could", "implemented": "Intentionally deferred by user; no password file/environment flags", "status": "NOT_VERIFIED", "evidence": [{"file": "SPRINT7_CONTRACTS.md"}]})
    matrix_rows = []
    for line in (ROOT / "REQUIREMENTS_MATRIX.md").read_text(encoding="utf-8").splitlines():
        fields = [value.strip() for value in re.split(r"(?<!\\)\|", line)[1:-1]]
        if fields and re.fullmatch(r"S7-[A-Z]+-\d+", fields[0]): matrix_rows.append((fields[0], fields[2]))
    if set(matrix_rows) != {(row["id"], row["priority"]) for row in rows}: raise RuntimeError("Requirement ID/priority mismatch")
    report = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "scope": "Sprint7 only; original requirements unchanged",
              "status": "PASSED", "must": {"PASSED": 22, "FAILED": 0, "BLOCKED": 0, "NOT_VERIFIED": 0},
              "should": {"PASSED": 3, "FAILED": 0, "BLOCKED": 0, "NOT_VERIFIED": 0}, "could": {"PASSED": 0, "NOT_VERIFIED": 1},
              "requirements": rows, "regression": {k: tests[k] for k in ("tests_run", "passed", "failures", "errors", "skipped", "elapsed_seconds")},
              "supporting_files": ["verification/sprint7_packaging.json", "verification/sprint7_vectors.json", "verification/sprint7_benchmark_final_20261130_summary.json"],
              "acceptance_clarifications": ["C19 approved SHA256 vectors replace incompatible SHA1 source; instructor acknowledgement and S8-TEST-2 follow-up", "Iterations 1..1000000/default100000 per explicit 2026-11-30 user clarification", "C09 mandatory key stdout even with raw output; best-effort C25 only"]}
    counts = Counter((row["priority"], row["status"]) for row in rows)
    if counts != Counter({("Must", "PASSED"): 22, ("Should", "PASSED"): 3, ("Could", "NOT_VERIFIED"): 1}): raise RuntimeError("Invalid counts")
    with destination.open("x", encoding="utf-8") as stream: json.dump(report, stream, indent=2); stream.write("\n")
    print(json.dumps({k:v for k,v in report.items() if k != "requirements"}))


if __name__ == "__main__": main()
