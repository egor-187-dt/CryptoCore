"""Trace all original m5 Must to a fresh full regression and real evidence."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regression", default="verification/sprint5_wheel_tests.json")
    parser.add_argument("--output", type=Path, default=ROOT / "verification/sprint5_requirements.json")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Existing audit is preserved; choose another --output")
    reg = load(args.regression)
    passed = set(reg["passed_ids"])
    old = load("verification/sprint4_final_wheel_tests.json")
    wheel = load("verification/sprint5_packaging.json")
    memory = load("verification/sprint5_memory.json")
    pilot = load("verification/sprint5_memory_pilot.json")
    protocol = load("verification/sprint5_memory_protocol.json")
    fixture = load("tests/vectors/rfc4231_hmac_sha256.json")
    current = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
               for p in sorted((ROOT / "src/cryptocore").rglob("*.py"))}
    reg_ok = reg["complete"] and reg["tests_run"] == reg["passed"] and not any(reg[k] for k in ("failures", "errors", "skipped"))
    memory_ok = (memory["status"] == pilot["status"] == protocol["pilot_status"] == "PASSED"
                 and memory["exit_code"] == 0 and memory["matches_independent_hmac"]
                 and memory["bytes_processed"] == memory["input_bytes"] == protocol["full_bytes"]
                 and memory["bytes_processed"] > memory["process_memory_limit_bytes"]
                 and memory["hmac_sha256"] == memory["independent_hmac_sha256"]
                 and memory["source_sha256"] == current and memory["over_limit_allocation_denied"]
                 and memory["max_chunk_bytes"] <= 65536 and memory["max_tail_bytes"] < 64
                 and memory["windows_job"]["process_memory_limit"] == memory["process_memory_limit_bytes"]
                 and memory["windows_job"]["peak_process_commit_bytes"] <= memory["process_memory_limit_bytes"]
                 and memory["peak_working_set_bytes"] <= memory["process_memory_limit_bytes"])
    unit = "tests.unit.test_s5_hmac.HMACTests."
    cli = "tests.integration.test_s5_hmac_cli.HMACCLITests."
    evidence = "tests.integration.test_s5_evidence.HMACMemoryEvidenceTests.test_completed_file_larger_than_available_process_memory"
    rows = []

    def add(identifier, implementation, tests=(), condition=True, proof=(), priority="Must"):
        missing = [test for test in tests if test not in passed]
        rows.append({"id": identifier, "priority": priority, "implemented": implementation,
                     "status": "PASSED" if reg_ok and condition and not missing else "NOT_VERIFIED",
                     "tested_by": list(tests), "missing_test_ids": missing,
                     "evidence": [args.regression] + list(proof)})

    add("S5-STR-1", "Prior 85 test IDs all passed again; isolated wheel retains prior APIs/CLI",
        condition=set(old["passed_ids"]) <= passed and wheel["status"] == "PASSED" and wheel["required_sources_match"],
        proof=["verification/sprint5_packaging.json"])
    add("S5-STR-2", "cryptocore.mac.HMAC plus bounded MAC record IO in installed package",
        [unit + "test_own_sha256_and_no_library_mac_computation"],
        condition=wheel["api"]["hmac_api_cases"] == 15)
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    add("S5-STR-3", "README describes generation, verification, secret keys and HMAC security",
        [cli + "test_rfc_file_stdout_and_output_format", cli + "test_generate_then_verify_and_flexible_record"],
        condition=all(word in readme for word in ("HMAC", "--hmac", "--key", "--verify", "RFC 2104")), proof=["README.md"])
    add("S5-CLI-1", "dgst --hmac dispatches own HMAC-SHA256", [cli + "test_rfc_file_stdout_and_output_format"])
    add("S5-CLI-2", "Required explicit even-length hex key, variable length; no key in ordinary dgst",
        [cli + "test_key_lengths_empty_file_and_implicit_sha256", cli + "test_invalid_arguments_preserve_output_and_do_not_echo_key"])
    add("S5-CLI-3", "64 lowercase hex digits, one space, input path, UTF-8/LF", [cli + "test_rfc_file_stdout_and_output_format"])
    add("S5-MAC-1", "RFC 2104 construction calls own SHA256; library only compares tags",
        [unit + "test_own_sha256_and_no_library_mac_computation", unit + "test_rfc4231_all_seven_cases"])
    add("S5-MAC-2", "Hash keys longer than 64 bytes; zero pad short keys",
        [unit + "test_key_normalization_and_zero_padding", unit + "test_key_and_message_boundaries_against_independent_hmac"])
    add("S5-MAC-3", "Inner/outer hashes with 0x36/0x5c pads, snapshot digest", [unit + "test_rfc4231_all_seven_cases", unit + "test_digest_snapshots_copy_and_update_after_digest"])
    add("S5-MAC-4", "Variable bytes key including empty, 16/64/100/131/1024 bytes", [unit + "test_key_and_message_boundaries_against_independent_hmac"])
    add("S5-MAC-5", "Bounded state and 65536-byte file reads", [evidence, unit + "test_random_stream_partitions"], condition=memory_ok, proof=["verification/sprint5_memory.json"])
    add("S5-IO-1", "Binary file/stdin chunks using shared digest_input", [cli + "test_stdin_and_multiple_real_file_chunks", evidence], condition=memory_ok)
    add("S5-IO-2", "Bounded UTF-8/BOM expected-record parsing; full hex tag, filename ignored",
        [cli + "test_generate_then_verify_and_flexible_record", cli + "test_malformed_or_oversized_expected_mac"])
    add("S5-IO-3", "Atomic HMAC record publication; preserve source/output on errors",
        [cli + "test_rfc_file_stdout_and_output_format", cli + "test_partial_read_and_publish_failures_preserve_output", cli + "test_missing_files_directories_and_output_aliases"])
    rfc_results = reg["metrics"].get("rfc4231_hmac_sha256_cases", [])
    add("S5-TEST-1", "RFC 4231 cases 1-7 from official hex fields; case 5 is explicitly a prefix check",
        [unit + "test_rfc4231_all_seven_cases"], condition=len(rfc_results) == len(fixture["cases"]) == 7 and all(r["status"] == "PASSED" for r in rfc_results),
        proof=["tests/vectors/rfc4231_hmac_sha256.json"])
    add("S5-TEST-2", "Generate then verify same MAC, exit 0 and explicit success", [cli + "test_generate_then_verify_and_flexible_record"])
    add("S5-TEST-3", "A one-bit input change fails verification, exit 1", [cli + "test_one_bit_file_tamper_is_rejected"])
    add("S5-TEST-4", "Wrong key and corrupted full tag fail; binary compare_digest is exercised",
        [cli + "test_wrong_key_and_corrupted_tag_are_rejected", unit + "test_full_tag_verification_and_constant_time_helper"])
    add("S5-TEST-5", "16/64/100 byte keys plus boundary keys independently verified", [unit + "test_key_and_message_boundaries_against_independent_hmac", cli + "test_key_lengths_empty_file_and_implicit_sha256"])
    add("S5-TEST-6", "Empty message/file, including empty-key API", [unit + "test_key_and_message_boundaries_against_independent_hmac", cli + "test_key_lengths_empty_file_and_implicit_sha256"])
    add("S5-TEST-7", "Actual complete 100663297-byte HMAC under enforced 64 MiB process limit",
        [evidence], condition=memory_ok, proof=["verification/sprint5_memory.json", "verification/sprint5_memory_protocol.json"])
    add("S5-CLI-4", "--verify is implemented because IO-2/TEST-2..4 require it (C10)",
        [cli + "test_generate_then_verify_and_flexible_record", cli + "test_wrong_key_and_corrupted_tag_are_rejected"], priority="Should")
    must = [r for r in rows if r["priority"] == "Must"]
    original = []
    for line in (ROOT / "requirements/sprints/m5.md").read_text(encoding="utf-8").splitlines():
        match = re.match(r"\|\s*([A-Z]+-\d+)\s*\|.*\|\s*Must\s*\|$", line)
        if match:
            original.append("S5-" + match.group(1))
    if len(original) != 21 or set(original) != {r["id"] for r in must}:
        raise RuntimeError("Audit does not cover exactly all 21 original m5 Must")
    record = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "counts": dict(Counter(r["status"] for r in must)),
              "requirements": rows, "ready": all(r["status"] == "PASSED" for r in rows),
              "previous_85_tests_passed_again": set(old["passed_ids"]) <= passed,
              "source_sha256": current, "sprint6_started": any((ROOT / "src/cryptocore" / p).exists() for p in ("aead", "kdf", "modes/gcm.py"))}
    args.output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in record.items() if k not in ("requirements", "source_sha256")}, indent=2))
    if not record["ready"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
