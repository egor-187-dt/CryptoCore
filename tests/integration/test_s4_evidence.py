"""Integrity of published NIST fixtures and completed large-file evidence."""
import ast
import hashlib
import json
from pathlib import Path
import random
import unittest

from cryptocore.hash import SHA256, SHA3_256
from tests.support import METRICS, ROOT


class HashEvidenceTests(unittest.TestCase):
    def test_original_nist_fixture_hashes(self):
        folder = ROOT / "tests/vectors/nist"
        metadata = json.loads((folder / "SOURCES.json").read_text(encoding="utf-8"))
        for collection in metadata["archives"]:
            self.assertTrue(collection["url"].startswith("https://csrc.nist.gov/"))
            for relative, fixture in collection["files"].items():
                path = ROOT / relative
                self.assertEqual(path.stat().st_size, fixture["bytes"])
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), fixture["sha256"])

    def test_hash_implementation_has_no_library_hashes(self):
        forbidden = {"hashlib", "Crypto", "Cryptodome", "cryptography", "ssl", "ctypes", "subprocess"}
        for path in (ROOT / "src/cryptocore/hash").glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [item.name for item in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                else:
                    continue
                self.assertFalse({name.split(".")[0] for name in names} & forbidden, path.name)

    def test_one_bit_avalanche(self):
        values = {}
        for cls in (SHA256, SHA3_256):
            left, right = cls(), cls()
            left.update(b"Hello, world!")
            right.update(b"Iello, world!")  # H xor I == 1: exactly one bit.
            distance = (int.from_bytes(left.digest()) ^ int.from_bytes(right.digest())).bit_count()
            self.assertTrue(100 < distance < 156, (cls.name, distance))
            values[cls.name] = distance
        METRICS["one_bit_hash_distances"] = values

    def test_randomized_stream_partitions(self):
        random_fixture = random.Random(0x20261804)  # Test data only, never a CSPRNG.
        cases = 0
        for cls, oracle in ((SHA256, hashlib.sha256), (SHA3_256, hashlib.sha3_256)):
            for _ in range(80):
                data = random_fixture.randbytes(random_fixture.randrange(0, 4097))
                context = cls()
                offset = 0
                while offset < len(data):
                    take = random_fixture.randrange(1, 301)
                    context.update(data[offset:offset + take])
                    offset += take
                    context.update(b"")
                    snapshot = context.copy()
                    self.assertEqual(snapshot.digest(), oracle(data[:min(offset, len(data))]).digest())
                self.assertEqual(context.digest(), oracle(data).digest())
                cases += 1
        METRICS["randomized_hash_stream_partition_cases"] = cases

    def test_completed_large_hash_runs(self):
        missing = [name for name in ("sha256", "sha3-256")
                   if not (ROOT / f"verification/stage2_large_{name}.json").is_file()]
        if missing:
            self.skipTest("Required real >1 GB runs incomplete: " + ", ".join(missing))
        sources = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in (ROOT / "src/cryptocore/hash").glob("*.py")}
        for algorithm in ("sha256", "sha3-256"):
            record = json.loads((ROOT / f"verification/stage2_large_{algorithm}.json").read_text(encoding="utf-8"))
            self.assertEqual(record["status"], "PASSED")
            self.assertEqual(record["exit_code"], 0)
            self.assertGreater(record["bytes_processed"], 1000000000)
            self.assertEqual(record["bytes_processed"], record.get("input_bytes", record["bytes_processed"]))
            self.assertEqual(record["digest"], record["hashlib_digest"])
            self.assertEqual(record["source_sha256"], sources)
            self.assertTrue(record["over_limit_allocation_denied"])
            self.assertLess(record["process_memory_limit_bytes"], record["bytes_processed"])
            self.assertLessEqual(record["windows_job"]["peak_process_commit_bytes"], record["process_memory_limit_bytes"])
            self.assertLessEqual(record["peak_working_set_bytes"], record["process_memory_limit_bytes"])
            self.assertLess(record["max_tail_bytes"], 64 if algorithm == "sha256" else 136)
        METRICS["completed_large_hash_runs"] = 2
