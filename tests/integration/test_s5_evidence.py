"""Validate the real completed memory-limited HMAC run without rerunning it."""
import hashlib
import json
import unittest

from tests.support import METRICS, ROOT


class HMACMemoryEvidenceTests(unittest.TestCase):
    def test_completed_file_larger_than_available_process_memory(self):
        path = ROOT / "verification/sprint5_memory.json"
        if not path.is_file():
            self.skipTest("Required real HMAC memory-limited run not yet completed")
        record = json.loads(path.read_text())
        self.assertEqual(record["status"], "PASSED")
        self.assertEqual(record["exit_code"], 0)
        self.assertEqual(record["bytes_processed"], record["input_bytes"])
        self.assertGreater(record["bytes_processed"], record["process_memory_limit_bytes"])
        self.assertEqual(record["hmac_sha256"], record["independent_hmac_sha256"])
        self.assertTrue(record["matches_independent_hmac"])
        self.assertTrue(record["over_limit_allocation_denied"])
        limit = record["process_memory_limit_bytes"]
        self.assertEqual(record["windows_job"]["process_memory_limit"], limit)
        self.assertLessEqual(record["windows_job"]["peak_process_commit_bytes"], limit)
        self.assertLessEqual(record["peak_working_set_bytes"], limit)
        self.assertLessEqual(record["max_chunk_bytes"], 65536)
        self.assertLess(record["max_tail_bytes"], 64)
        current = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in sorted((ROOT / "src/cryptocore").rglob("*.py"))}
        self.assertEqual(record["source_sha256"], current)
        METRICS["hmac_memory_limited_full_run"] = {
            "status": record["status"], "bytes": record["bytes_processed"],
            "limit": limit, "peak_working_set_bytes": record["peak_working_set_bytes"],
            "peak_private_commit_bytes": record["windows_job"]["peak_process_commit_bytes"],
            "seconds": record["seconds"]}
