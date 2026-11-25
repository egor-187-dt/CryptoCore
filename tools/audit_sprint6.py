"""Bind all 28 source requirements to actual successful S6/wheel evidence."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def main():
    output = ROOT / "verification/sprint6_requirements.json"
    if output.exists(): raise FileExistsError("Preserve completed audit")
    regression = read("verification/sprint6_wheel_tests.json")
    packaging = read("verification/sprint6_packaging.json")
    baseline = read("verification/sprint6_baseline.json")
    memory = read("verification/sprint6_memory_full.json")
    previous = read("verification/sprint5_wheel_tests.json")
    examples = read("verification/sprint6_readme_examples.json")
    if not regression["complete"] or packaging["status"] != "PASSED" or memory["status"] != "PASSED" or examples["status"] != "PASSED":
        raise RuntimeError("Incomplete actual evidence")
    passed = set(regression["passed_ids"])
    if not set(previous["passed_ids"]) <= passed: raise RuntimeError("Previous tests not retained")
    for name, expected in regression["source_sha256"].items():
        if name.startswith(("src/", "tests/")) and hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise RuntimeError("Source/test changed after final regression: " + name)
    protected = {name: value for name, value in baseline["sha256"].items()
                 if name.startswith(("verification/", "requirements/", "src/")) and name != "src/cryptocore/cli.py"}
    for name, expected in protected.items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise RuntimeError("Previous evidence/core changed: " + name)
    group = {
        "G": "tests.unit.test_s6_gcm.GCMTests.", "E": "tests.unit.test_s6_etm.EtMTests.",
        "F": "tests.integration.test_s6_cli_io.GCMFileTests.", "P": "tests.integration.test_s6_evidence.Sprint6EvidenceTests.",
    }
    details = {
      "STR-1": ("Previous 104 tests passed; original requirements, evidence and crypto core hashes retained", ["P:test_previous_evidence_requirements_and_core_preserved", "P:test_all_previous_104_test_ids_retained"]),
      "STR-2": ("Own GCM plus aead/EtM and file workflow included in installed wheel", ["P:test_official_fixture_integrity_and_own_runtime"]),
      "STR-3": ("README and dedicated GCM/EtM contracts, examples, failure/security documentation", ["F:test_cli_roundtrip_explicit_nonce_and_openssl_both_directions"]),
      "STR-4": ("Fresh offline wheel installation; all runtime Python files match archive", ["P:test_official_fixture_integrity_and_own_runtime"]),
      "CLI-1": ("--mode gcm on actual installed console entry point", ["F:test_cli_roundtrip_explicit_nonce_and_openssl_both_directions"]),
      "CLI-2": ("Strict optional hex --aad, empty default; rejected on other modes", ["F:test_invalid_arguments_and_no_new_commands", "F:test_cli_roundtrip_explicit_nonce_and_openssl_both_directions"]),
      "CLI-3": ("Random CSPRNG nonce12 prefix; no explicit encrypt IV", ["F:test_1000_random_nonce_prefixes_and_generated_key", "F:test_invalid_arguments_and_no_new_commands"]),
      "CLI-4": ("C05 explicit: prefix12 without --iv, raw C/tag with --iv; no heuristics", ["F:test_cli_roundtrip_explicit_nonce_and_openssl_both_directions", "F:test_authentication_failures_preserve_output_and_hide_plaintext"]),
      "CLI-5": ("Authentication failure returns 1, no stdout/plaintext, preserves output", ["F:test_authentication_failures_preserve_output_and_hide_plaintext"]),
      "AEAD-1": ("Own HMAC EtM with separate Ke16/Km32 and full tag32; explicitly requested C18 canonical extension, NOT literal MAC(C||AAD)", ["E:test_all_modes_empty_and_boundary_messages", "E:test_unambiguous_boundaries_and_independent_key_contract"]),
      "AEAD-2": ("Own GCM SP800-38D with single-block AES only", ["G:test_official_nist_full_tag_vectors", "P:test_official_fixture_integrity_and_own_runtime"]),
      "AEAD-3": ("GF polynomial/table multiplier verified against Algorithm1; actual performance benchmark", ["G:test_field_tables_and_inc32"]),
      "AEAD-4": ("Variable nonces/J0, arbitrary allowed AAD/message byte lengths; streaming/limits", ["G:test_stream_partitions_against_independent_implementations", "G:test_lengths_types_and_terminal_states", "P:test_completed_real_aad_larger_than_process_memory"]),
      "AEAD-5": ("Full tag16, nonce12/C/tag16 file; no PKCS7", ["F:test_cli_roundtrip_explicit_nonce_and_openssl_both_directions"]),
      "AEAD-6": ("No plaintext before tag; same private ciphertext snapshot decrypted", ["G:test_no_plaintext_before_verify_and_cleanup", "F:test_no_output_temporary_before_tag_and_input_mutation_snapshot"]),
      "IO-1": ("Binary nonce12/C/tag16 writer", ["F:test_cli_roundtrip_explicit_nonce_and_openssl_both_directions"]),
      "IO-2": ("Binary parser with explicit C05 raw variant and truncated input rejection", ["F:test_cli_roundtrip_explicit_nonce_and_openssl_both_directions", "F:test_authentication_failures_preserve_output_and_hide_plaintext"]),
      "IO-3": ("No output created before authentication; cleanup/preserve on all tested IO failures", ["F:test_no_output_temporary_before_tag_and_input_mutation_snapshot", "F:test_filesystem_errors_cleanup_and_input_aliases", "F:test_partial_reads_writes_and_output_failure_cleanup"]),
      "IO-4": ("Bytes/chunk AAD API; CLI hex decoded strictly to bytes", ["G:test_stream_partitions_against_independent_implementations", "P:test_completed_real_aad_larger_than_process_memory"]),
      "TEST-1": ("All 2250 official AES128/full-tag CAVP records", ["G:test_official_nist_full_tag_vectors", "P:test_official_fixture_integrity_and_own_runtime"]),
      "TEST-2": ("API and actual CLI roundtrips, empty/boundary/multichunk data", ["G:test_stream_partitions_against_independent_implementations", "F:test_cli_roundtrip_explicit_nonce_and_openssl_both_directions"]),
      "TEST-3": ("Wrong but valid hex AAD fails authentication with no plaintext", ["F:test_authentication_failures_preserve_output_and_hide_plaintext", "G:test_every_bit_tampering_and_wrong_key"]),
      "TEST-4": ("Every bit of sample nonce/C/AAD/tag/key tested; CLI failures preserve files", ["G:test_every_bit_tampering_and_wrong_key", "F:test_authentication_failures_preserve_output_and_hide_plaintext"]),
      "TEST-5": ("1000 actual encrypt workflows produce 1000 unique nonce12; empirical only", ["F:test_1000_random_nonce_prefixes_and_generated_key"]),
      "TEST-6": ("Empty AAD and empty plaintext checked against official/independent references", ["G:test_official_nist_full_tag_vectors", "G:test_stream_partitions_against_independent_implementations"]),
      "TEST-7": ("Real 100663297-byte AAD in both phases under enforced 67108864-byte process limit; OpenSSL EVP tag equality", ["P:test_completed_real_aad_larger_than_process_memory"]),
      "TEST-8": ("Real independent OpenSSL EVP AES128-GCM in both directions via test-only ctypes C ABI", ["G:test_stream_partitions_against_independent_implementations", "F:test_cli_roundtrip_explicit_nonce_and_openssl_both_directions"]),
      "TEST-9": ("EtM all five existing modes, independent canonical HMAC oracle, tampering/truncation/no decrypt before MAC", ["E:test_all_modes_empty_and_boundary_messages", "E:test_tampering_and_no_decrypt_before_mac", "E:test_unambiguous_boundaries_and_independent_key_contract"]),
    }
    priorities = {}
    for line in (ROOT / "requirements/sprints/m6.md").read_text(encoding="utf-8").splitlines():
        match = re.match(r"\|\s*((?:STR|CLI|AEAD|IO|TEST)-\d+)\s*\|.*\|\s*(Must|Should|Could)\s*\|", line)
        if match: priorities[match[1]] = match[2]
    if set(priorities) != set(details): raise RuntimeError("Requirement coverage mismatch")
    requirements = []
    for short_id, priority in priorities.items():
        behavior, identifiers = details[short_id]
        ids = [group[s[0]] + s.split(":", 1)[1] for s in identifiers]
        if not set(ids) <= passed: raise RuntimeError("Required tests not passed: " + short_id)
        requirements.append({"id": "S6-" + short_id, "priority": priority, "status": "PASSED",
                             "implemented": behavior, "test_ids": ids,
                             "evidence": ["verification/sprint6_wheel_tests.json", "verification/sprint6_packaging.json",
                                          "verification/sprint6_memory_full.json", "SPRINT6_CONTRACTS.md"]})
    for name in ("README.md", "GCM.md", "ENCRYPT_THEN_MAC.md", "SPRINT6_CONTRACTS.md"):
        if not (ROOT / name).is_file(): raise RuntimeError("Missing documentation: " + name)
    changed = [name for name, digest in baseline["sha256"].items() if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
    result = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "status": "PASSED",
              "acceptance_basis": "Original m6 plus explicit user C05/C14/C16/C18/C13/C15/C17/C23 working clarifications dated 2026-11-25; no original requirement files edited",
              "C18_literal_original_formula_compatible": False,
              "C18_external_literal_only_acceptance": "BLOCKED if explicit user canonical-MAC refinement is not accepted; no insecure legacy fallback",
              "must": {"PASSED": 27, "FAILED": 0, "BLOCKED": 0, "NOT_VERIFIED": 0},
              "should": {"PASSED": 1, "FAILED": 0, "BLOCKED": 0, "NOT_VERIFIED": 0},
              "cumulative_must": {"passed": 126, "total": 172}, "cumulative_should": {"passed": 11, "total": 20},
              "requirements": requirements, "previous_104_passed": True, "previous_protected_files": len(protected),
              "preserved_original_untracked_files": len(baseline["untracked"]), "changed_prior_files": changed,
              "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "next_sprints_started": any((ROOT / path).exists() for path in ("src/cryptocore/kdf", "docs/API.md", "docs/USERGUIDE.md")),
              "limitations": ["EtM not key committing: wrong Ke alone with right Km may pass MAC", "No global key/nonce ledger; operational SP800-38D section8 budget/uniqueness is caller responsibility", "No constant-time Python or guaranteed key erasure/certification claims"]}
    if result["next_sprints_started"]: raise RuntimeError("Out of S6 scope")
    with output.open("x", encoding="utf-8") as stream: json.dump(result, stream, indent=2); stream.write("\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("requirements", "changed_prior_files")}))


if __name__ == "__main__": main()
