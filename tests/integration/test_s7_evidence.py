"""Require real completed measurements and preserve the prior acceptance base."""
import ast
import hashlib
import json
import unittest

from tests.evidence import original_bytes
from tests.support import ROOT, METRICS


class Sprint7EvidenceTests(unittest.TestCase):
    def test_previous_algorithms_requirements_and_60_results_preserved(self):
        baseline = json.loads((ROOT / "verification/sprint7_baseline.json").read_text())
        self.assertEqual(baseline["head"], "845033f6f5894b97b0ec56047a1f428294f7bdc6")
        self.assertEqual(len(baseline["untracked"]), 60)
        allowed = {"src/cryptocore/cli.py", "tests/integration/test_stage1_audit.py",
                   "tests/integration/test_s5_evidence.py", "tests/integration/test_s6_evidence.py"}
        checked = 0
        for name, digest in baseline["sha256"].items():
            if name.startswith(("src/", "tests/", "requirements/", "verification/")) and name not in allowed:
                if name in ("src/cryptocore/file_io.py", "src/cryptocore/dgst.py"):
                    # S8 adds checked writes, covered by new actual IO tests.
                    before = json.loads((ROOT / "verification/sprint8_baseline.json").read_text())
                    self.assertEqual(before["sha256"][name], digest)
                    continue
                data = original_bytes(name) if name.startswith("verification/") else (ROOT / name).read_bytes()
                if name == "src/cryptocore/__init__.py":
                    data = data.replace(b'__version__ = "1.0.0"', b'__version__ = "0.1.0"')
                self.assertEqual(hashlib.sha256(data).hexdigest(), digest, name)
                checked += 1
        for name in baseline["untracked"]:
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), baseline["sha256"][name], name)
        METRICS["s7_preservation"] = {"legacy_untracked_results": 60, "protected_files": checked, "all_hashes_match": True}

    def test_all_previous_126_test_ids_remain(self):
        previous = json.loads((ROOT / "verification/sprint6_wheel_tests.json").read_text())
        current = set()
        for path in (ROOT / "tests").rglob("test*.py"):
            module = ".".join(path.relative_to(ROOT).with_suffix("").parts)
            for cls in ast.parse(path.read_text(encoding="utf-8")).body:
                if isinstance(cls, ast.ClassDef):
                    for method in cls.body:
                        if isinstance(method, ast.FunctionDef) and method.name.startswith("test_"):
                            current.add(f"{module}.{cls.name}.{method.name}")
        self.assertEqual(previous["tests_run"], 126)
        self.assertTrue(set(previous["passed_ids"]) <= current)

    def test_real_10k_100k_1m_measurements_match_current_kdf(self):
        records = []
        for count in (10000, 100000, 1000000):
            record = json.loads((ROOT / f"verification/sprint7_benchmark_final_20261130_{count}.json").read_text())
            self.assertEqual(record["status"], "PASSED")
            self.assertEqual(record["iterations"], count)
            self.assertEqual(record["dklen"], 32)
            self.assertEqual(record["derived_key_hex"], record["independent_hashlib_hex"])
            self.assertTrue(record["matches_independent"])
            self.assertGreater(record["seconds"], 0)
            self.assertGreater(record["peak_working_set_bytes"], 0)
            for name, digest in record["source_sha256"].items():
                self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), digest, name)
            records.append({k: record[k] for k in ("iterations", "dklen", "seconds", "peak_working_set_bytes", "peak_pagefile_bytes")})
        METRICS["s7_performance"] = records

    def test_fixture_provenance_and_own_runtime_dependencies(self):
        provenance = json.loads((ROOT / "verification/sprint7_vectors.json").read_text())
        fixture = ROOT / "tests/vectors/rfc7914_pbkdf2_sha256.json"
        self.assertEqual(hashlib.sha256(fixture.read_bytes()).hexdigest(), provenance["fixture_sha256"])
        forbidden = {"hashlib", "hmac", "Crypto", "Cryptodome", "cryptography", "ctypes", "subprocess"}
        for path in (ROOT / "src/cryptocore/kdf").glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                names = [n.name for n in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
                self.assertFalse({name.split(".")[0] for name in names} & forbidden, path.name)
