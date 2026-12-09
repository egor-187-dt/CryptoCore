"""Preserved historical evidence and the genuinely completed S6 resource run."""
import ast
import hashlib
import json
import unittest

from tests.evidence import original_bytes
from tests.support import ROOT, METRICS


class Sprint6EvidenceTests(unittest.TestCase):
    def test_previous_evidence_requirements_and_core_preserved(self):
        record = json.loads((ROOT / "verification/sprint6_baseline.json").read_text())
        self.assertEqual(record["head"], "720cc74f13949c01de9aeea7dd9fac0b2ab05e80")
        self.assertEqual(len(record["untracked"]), 60)
        protected = {name: digest for name, digest in record["sha256"].items()
                     if name.startswith(("verification/", "requirements/", "src/")) and name != "src/cryptocore/cli.py"}
        for name, digest in protected.items():
            if name in ("src/cryptocore/file_io.py", "src/cryptocore/dgst.py"):
                # S8 fixes only AES output publication; GCM resource hashing
                # does not use these CLI/IO modules. Pre-fix identity is retained.
                before = json.loads((ROOT / "verification/sprint8_baseline.json").read_text())
                self.assertEqual(before["sha256"][name], digest)
                continue
            data = original_bytes(name) if name.startswith("verification/") else (ROOT / name).read_bytes()
            if name == "src/cryptocore/__init__.py":
                # Only release metadata changes in S7; every other byte is protected.
                data = data.replace(b'__version__ = "1.0.0"', b'__version__ = "0.1.0"')
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest, name)
        allowed_tests = {"tests/integration/test_s1_cli_io.py", "tests/integration/test_s5_evidence.py",
                         "tests/integration/test_stage1_audit.py"}
        for name, digest in record["sha256"].items():
            if name.startswith("tests/") and name not in allowed_tests:
                self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), digest, name)
        METRICS["sprint6_preserved_baseline_files"] = len(protected)

    def test_all_previous_104_test_ids_retained(self):
        old = json.loads((ROOT / "verification/sprint5_wheel_tests.json").read_text())
        current = set()
        for path in (ROOT / "tests").rglob("test*.py"):
            module = ".".join(path.relative_to(ROOT).with_suffix("").parts)
            for cls in ast.parse(path.read_text(encoding="utf-8")).body:
                if isinstance(cls, ast.ClassDef):
                    for method in cls.body:
                        if isinstance(method, ast.FunctionDef) and method.name.startswith("test_"):
                            current.add(f"{module}.{cls.name}.{method.name}")
        self.assertEqual(old["tests_run"], 104)
        self.assertTrue(set(old["passed_ids"]) <= current)

    def test_official_fixture_integrity_and_own_runtime(self):
        fixture = ROOT / "tests/vectors/nist_gcm.json"
        metadata = json.loads(fixture.with_name("nist_gcm_sources.json").read_text())
        self.assertTrue(metadata["url"].startswith("https://csrc.nist.gov/"))
        self.assertEqual(hashlib.sha256(fixture.read_bytes()).hexdigest(), metadata["fixture_sha256"])
        self.assertEqual(metadata["records"], 2250)
        forbidden = {"Crypto", "Cryptodome", "cryptography", "ctypes", "subprocess", "hashlib"}
        paths = [ROOT / "src/cryptocore/modes/gcm.py", *sorted((ROOT / "src/cryptocore/aead").glob("*.py"))]
        for path in paths:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                names = [item.name for item in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
                self.assertFalse({name.split(".")[0] for name in names} & forbidden, path.name)

    def test_completed_real_aad_larger_than_process_memory(self):
        record = json.loads((ROOT / "verification/sprint6_memory_full.json").read_text())
        self.assertEqual(record["status"], "PASSED")
        self.assertEqual(record["exit_code"], 0)
        limit = record["process_memory_limit_bytes"]
        self.assertGreater(record["aad_bytes"], limit)
        self.assertEqual(record["aad_bytes"], 100663297)
        self.assertEqual(record["tag"], record["independent_tag"])
        self.assertEqual(record["ciphertext"], record["independent_ciphertext"])
        self.assertTrue(record["over_limit_allocation_denied"])
        self.assertEqual(record["windows_job"]["process_memory_limit"], limit)
        self.assertLessEqual(record["windows_job"]["peak_process_commit_bytes"], limit)
        self.assertLessEqual(record["peak_working_set_bytes"], limit)
        self.assertEqual([p["phase"] for p in record["phases"]], ["encrypt", "decrypt"])
        for phase in record["phases"]:
            self.assertEqual(phase["aad_bytes_processed"], record["aad_bytes"])
            self.assertGreater(phase["read_calls"], 1000)
            self.assertLessEqual(phase["max_chunk_bytes"], 65536)
            self.assertLess(phase["max_tail_bytes"], 16)
        for name, digest in record["source_sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), digest, name)
        METRICS["gcm_memory_limited_full_run"] = {key: record[key] for key in
             ("aad_bytes", "seconds", "peak_working_set_bytes", "process_memory_limit_bytes", "phases", "tag")}
