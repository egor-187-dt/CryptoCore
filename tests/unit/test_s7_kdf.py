"""Independent mathematical oracles and RFC 7914 section 11, public fixtures."""
import hashlib
import hmac
import importlib
import json
import unittest
from unittest.mock import patch

from cryptocore.kdf import derive_key, pbkdf2_hmac_sha256 as pbkdf2
from cryptocore.kdf._common import MAX_DKLEN
from tests.support import ROOT, METRICS


def hierarchy_reference(master, context, length):
    return b"".join(hmac.digest(master, context.encode("utf-8") + i.to_bytes(4, "big"), "sha256")
                    for i in range(1, (length + 31) // 32 + 1))[:length]


class PBKDF2Tests(unittest.TestCase):
    def test_rfc7914_both_complete_vectors(self):
        fixture = json.loads((ROOT / "tests/vectors/rfc7914_pbkdf2_sha256.json").read_text())
        self.assertEqual(len(fixture["vectors"]), 2)
        self.assertEqual([v["iterations"] for v in fixture["vectors"]], [1, 80000])
        for vector in fixture["vectors"]:
            with self.subTest(iterations=vector["iterations"]):
                password, salt = bytes.fromhex(vector["password_hex"]), bytes.fromhex(vector["salt_hex"])
                actual = pbkdf2(password, salt, vector["iterations"], vector["dklen"])
                self.assertEqual(actual.hex(), vector["expected_hex"])
                self.assertEqual(actual, hashlib.pbkdf2_hmac("sha256", password, salt, vector["iterations"], vector["dklen"]))
        METRICS["s7_rfc7914"] = {"vectors": 2, "iterations": [1, 80000], "dklen": 64, "passed": True}

    def test_all_lengths_1_through_100_and_block_boundaries(self):
        for length in range(1, 101):
            with self.subTest(length=length):
                actual = pbkdf2(b"password", b"salt", 2, length)
                self.assertEqual(len(actual), length)
                self.assertEqual(actual, hashlib.pbkdf2_hmac("sha256", b"password", b"salt", 2, length))

    def test_empty_binary_short_long_passwords_and_salts(self):
        for password in (b"", b"\x00\xff", b"a" * 16, b"b" * 64, b"c" * 65, b"d" * 100, bytes(range(256)) * 4):
            for salt in (b"", b"\x00", b"short", bytes(range(16)), b"\xff\x00" * 256):
                self.assertEqual(pbkdf2(password, salt, 3, 33), hashlib.pbkdf2_hmac("sha256", password, salt, 3, 33))

    def test_determinism_and_full_iteration_xor(self):
        for count in (1, 2, 3, 17):
            expected = hashlib.pbkdf2_hmac("sha256", b"repeat", b"salt", count, 65)
            self.assertEqual(pbkdf2(b"repeat", b"salt", count, 65), expected)
            self.assertEqual(pbkdf2(b"repeat", b"salt", count, 65), expected)

    def test_types_ranges_and_overflow_before_prf(self):
        module = importlib.import_module("cryptocore.kdf.pbkdf2")
        with patch.object(module, "HMAC", side_effect=AssertionError("PRF must not start")):
            cases = [(b"p", b"s", n, 32) for n in (0, -1, 1000001, 2000000, True, 1.0, "1", None)]
            cases += [(b"p", b"s", 1, n) for n in (0, -1, MAX_DKLEN + 1, True, 1.0, "32", None)]
            cases += [(p, b"s", 1, 32) for p in ("p", bytearray(b"p"), memoryview(b"p"), None)]
            cases += [(b"p", s, 1, 32) for s in ("s", bytearray(b"s"), None)]
            for args in cases:
                with self.subTest(args=args), self.assertRaises((ValueError, TypeError)):
                    pbkdf2(*args)

    def test_maximum_normative_length_is_validated_without_real_allocation(self):
        module = importlib.import_module("cryptocore.kdf.pbkdf2")
        with patch.object(module, "bytearray", side_effect=MemoryError, create=True) as allocate:
            with self.assertRaises(MemoryError): pbkdf2(b"p", b"s", 1, MAX_DKLEN)
            allocate.assert_called_once_with(MAX_DKLEN)

    def test_mutable_work_buffer_wiped_on_success_and_failure(self):
        module = importlib.import_module("cryptocore.kdf.pbkdf2")
        captured = []
        original = module._wipe
        def observe(value):
            original(value)
            if value is not None: captured.append(bytes(value))
        with patch.object(module, "_wipe", side_effect=observe):
            self.assertEqual(pbkdf2(b"p", b"s", 2, 33), hashlib.pbkdf2_hmac("sha256", b"p", b"s", 2, 33))
            with patch.object(module, "HMAC", side_effect=RuntimeError("injected failure")):
                with self.assertRaises(RuntimeError): pbkdf2(b"p", b"s", 1, 16)
        self.assertEqual(captured, [bytes(33), bytes(16)])


class HierarchyTests(unittest.TestCase):
    def test_reference_multiblock_counter_and_lengths(self):
        master = bytes(range(32))
        for context in ("encryption", "authentication", "\u043a\u043b\u044e\u0447", "\u00e9", "e\u0301", "a\x00b"):
            for length in (1, 16, 31, 32, 33, 63, 64, 65, 100, 8193):
                actual = derive_key(master, context, length)
                self.assertEqual(actual, hierarchy_reference(master, context, length))
                self.assertEqual(actual, derive_key(master, context, length))

    def test_context_separation_and_same_context_prefix_property(self):
        master = bytes(range(32))
        keys = [derive_key(master, context, 64) for context in ("encryption", "authentication", "Encryption", "\u00e9", "e\u0301")]
        self.assertEqual(len(set(keys)), len(keys))
        self.assertEqual(derive_key(master, "encryption", 16), keys[0][:16])
        self.assertEqual(derive_key(master, "authentication", 32), keys[1][:32])

    def test_hierarchy_validation_and_counter_limit(self):
        invalid = [(b"", "ctx", 32), ("master", "ctx", 32), (b"m", "", 32), (b"m", b"ctx", 32), (b"m", None, 32)]
        invalid += [(b"m", "ctx", n) for n in (0, -1, MAX_DKLEN + 1, True, "1", None)]
        for args in invalid:
            with self.subTest(args=args), self.assertRaises((ValueError, TypeError)): derive_key(*args)

    def test_separate_keys_integrate_with_unchanged_etm(self):
        from cryptocore.aead.encrypt_then_mac import EncryptThenMAC
        master = pbkdf2(b"public example password", bytes(range(16)), 2, 32)
        ke, km = derive_key(master, "encryption", 16), derive_key(master, "authentication", 32)
        self.assertEqual(ke, hierarchy_reference(master, "encryption", 16))
        self.assertEqual(km, hierarchy_reference(master, "authentication", 32))
        etm = EncryptThenMAC(ke, km)
        frame = etm.encrypt(b"binary\x00message\xff", bytes(16), b"aad")
        self.assertEqual(etm.decrypt(frame, bytes(16), b"aad"), b"binary\x00message\xff")
