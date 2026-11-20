"""Authoritative RFC vectors and independent streaming HMAC checks."""
import ast
import hashlib
import hmac as reference
import json
import random
import unittest
from unittest.mock import patch

from cryptocore.hash import SHA256
from cryptocore.mac import HMAC
from tests.support import METRICS, ROOT


class HMACTests(unittest.TestCase):
    def test_rfc4231_all_seven_cases(self):
        fixture = json.loads((ROOT / "tests/vectors/rfc4231_hmac_sha256.json").read_text())
        self.assertEqual([case["case"] for case in fixture["cases"]], list(range(1, 8)))
        self.assertEqual(fixture["sources"]["4231"]["url"], "https://www.rfc-editor.org/rfc/rfc4231.txt")
        results = []
        for case in fixture["cases"]:
            with self.subTest(case=case["case"]):
                context = HMAC(bytes.fromhex(case["key_hex"]))
                data = bytes.fromhex(case["data_hex"])
                for offset in range(0, len(data), 7):
                    context.update(data[offset:offset + 7])
                expected = bytes.fromhex(case["expected_hex"])
                self.assertEqual(context.digest()[:len(expected)], expected)
                self.assertEqual(len(context.digest()), 32)
                self.assertEqual(context.digest(), reference.digest(bytes.fromhex(case["key_hex"]), data, "sha256"))
                results.append({"case": case["case"], "section": case["section"],
                                "expected_bytes": len(expected), "status": "PASSED"})
        METRICS["rfc4231_hmac_sha256_cases"] = results

    def test_key_and_message_boundaries_against_independent_hmac(self):
        cases = 0
        for key_length in (0, 1, 16, 31, 32, 63, 64, 65, 100, 131, 1024):
            key = bytes(index % 251 for index in range(key_length))
            for length in (0, 1, 55, 56, 63, 64, 65, 119, 120, 127, 128, 129, 257, 1024):
                with self.subTest(key_length=key_length, length=length):
                    data = bytes(index % 256 for index in range(length))
                    context = HMAC(key)
                    context.update(data)
                    self.assertEqual(context.digest(), reference.digest(key, data, "sha256"))
                    self.assertRegex(context.hexdigest(), r"^[0-9a-f]{64}$")
                    cases += 1
        METRICS["hmac_key_message_boundary_cases"] = cases

    def test_random_stream_partitions(self):
        random_data = random.Random(0x21044231)  # Public reproducible test data only.
        for _ in range(80):
            key = random_data.randbytes(random_data.randrange(0, 201))
            data = random_data.randbytes(random_data.randrange(0, 8193))
            context = HMAC(key)
            offset = 0
            while offset < len(data):
                take = random_data.randrange(1, 259)
                self.assertIsNone(context.update(data[offset:offset + take]))
                offset += take
                context.update(b"")
            self.assertEqual(context.digest(), reference.digest(key, data, "sha256"))
        METRICS["hmac_random_stream_partition_cases"] = 80

    def test_digest_snapshots_copy_and_update_after_digest(self):
        key = b"public fixture key"
        context = HMAC(key)
        context.update(b"prefix")
        expected = reference.digest(key, b"prefix", "sha256")
        self.assertEqual(context.digest(), expected)
        self.assertEqual(context.digest(), expected)
        self.assertEqual(context.hexdigest(), expected.hex())
        branch = context.copy()
        context.update(b"left")
        branch.update(b"right")
        self.assertEqual(context.digest(), reference.digest(key, b"prefixleft", "sha256"))
        self.assertEqual(branch.digest(), reference.digest(key, b"prefixright", "sha256"))

    def test_key_normalization_and_zero_padding(self):
        for length in (16, 64, 100, 131):
            key = bytes(range(length))
            normalized = key
            if length > 64:
                digest = SHA256()
                digest.update(key)
                normalized = digest.digest()
            normalized = normalized.ljust(64, b"\x00")
            first, second = HMAC(key), HMAC(normalized)
            first.update(b"binary\x00\xff\r\n")
            second.update(b"binary\x00\xff\r\n")
            self.assertEqual(first.digest(), second.digest())
            self.assertEqual(first.digest(), reference.digest(key, b"binary\x00\xff\r\n", "sha256"))

    def test_types_and_failed_update_preserves_state(self):
        for invalid in (None, 1, "key", bytearray(b"key"), memoryview(b"key")):
            with self.assertRaises(TypeError):
                HMAC(invalid)
        context = HMAC(b"")
        context.update(b"message")
        before = context.digest()
        for invalid in (None, 7, "message", bytearray(b"message"), memoryview(b"message")):
            with self.assertRaises(TypeError):
                context.update(invalid)
            self.assertEqual(context.digest(), before)
            with self.assertRaises(TypeError):
                context.verify(invalid)

    def test_full_tag_verification_and_constant_time_helper(self):
        context = HMAC(b"public fixture key")
        context.update(b"message")
        expected = context.digest()
        self.assertTrue(context.verify(expected))
        for tag in (b"", expected[:16], expected + b"\x00",
                    bytes([expected[0] ^ 1]) + expected[1:],
                    expected[:-1] + bytes([expected[-1] ^ 1])):
            self.assertFalse(context.verify(tag))
        with patch("cryptocore.mac.hmac.compare_digest", return_value=False) as compare:
            self.assertFalse(context.verify(expected))
            compare.assert_called_once_with(expected, expected)
        self.assertTrue(context.verify(expected))
        METRICS["hmac_constant_time_comparison_checked"] = True

    def test_own_sha256_and_no_library_mac_computation(self):
        path = ROOT / "src/cryptocore/mac/hmac.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                self.assertFalse({a.name.split(".")[0] for a in node.names} & {"hmac", "hashlib", "Crypto", "cryptography"})
            elif isinstance(node, ast.ImportFrom) and node.module == "hmac":
                self.assertEqual([a.name for a in node.names], ["compare_digest"])
        with patch("cryptocore.mac.hmac.SHA256", wraps=SHA256) as own:
            context = HMAC(b"k" * 100)
            context.update(b"message")
            self.assertEqual(context.digest(), reference.digest(b"k" * 100, b"message", "sha256"))
            self.assertEqual(own.call_count, 3)  # Long key plus inner and outer states.
        METRICS["hmac_uses_own_sha256"] = True
