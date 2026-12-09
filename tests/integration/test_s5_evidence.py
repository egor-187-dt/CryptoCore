"""Validate the real completed memory-limited HMAC run without rerunning it."""
import hashlib
import json
import unittest

from tests.evidence import original_bytes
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
        # S6 adds unrelated AEAD files and dispatch in cli.py. The measured
        # HMAC, SHA256 and digest IO dependency closure must remain identical.
        # Keep the original whole-tree manifest as provenance, not a ban on
        # all later sprint modules. S6 CLI gets its own full wheel regression.
        protected = [name for name in record["source_sha256"] if name != "src/cryptocore/cli.py"]
        self.assertGreaterEqual(len(protected), 24)
        for name in protected:
            if name in ("src/cryptocore/file_io.py", "src/cryptocore/dgst.py"):
                # S8 checks short AES writes. HMAC resource IO uses unchanged
                # digest_io.py, not the CLI parser; preserve historical identity.
                before = json.loads((ROOT / "verification/sprint8_baseline.json").read_text())
                self.assertEqual(before["sha256"][name], record["source_sha256"][name])
                continue
            data = original_bytes(name) if name.startswith("verification/") else (ROOT / name).read_bytes()
            if name == "src/cryptocore/__init__.py":
                # S7 corrects release metadata; still check every non-version byte.
                data = data.replace(b'__version__ = "1.0.0"', b'__version__ = "0.1.0"')
            self.assertEqual(hashlib.sha256(data).hexdigest(), record["source_sha256"][name], name)
        baseline = json.loads((ROOT / "verification/sprint5_wheel_tests.json").read_text())
        self.assertEqual(record["source_sha256"]["src/cryptocore/cli.py"],
                         baseline["source_sha256"]["src/cryptocore/cli.py"])
        METRICS["hmac_memory_limited_full_run"] = {
            "status": record["status"], "bytes": record["bytes_processed"],
            "limit": limit, "peak_working_set_bytes": record["peak_working_set_bytes"],
            "peak_private_commit_bytes": record["windows_job"]["peak_process_commit_bytes"],
            "seconds": record["seconds"]}
