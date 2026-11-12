"""All original NIST byte-message SHA-256 KAT plus streaming boundaries."""
import hashlib
import json
from pathlib import Path
import re
import unittest

from cryptocore.hash.sha256 import SHA256
from tests.support import METRICS, ROOT


def messages(path):
    text = path.read_text(encoding="ascii")
    return [(int(length), bytes.fromhex(message) if int(length) else b"", digest.lower())
            for length, message, digest in re.findall(
                r"Len = (\d+)\s+Msg = ([0-9a-fA-F]+)\s+MD = ([0-9a-fA-F]+)", text)]


class SHA256Tests(unittest.TestCase):
    def test_nist_all_short_and_long_messages(self):
        count = 0
        for filename in ("SHA256ShortMsg.rsp", "SHA256LongMsg.rsp"):
            vectors = messages(ROOT / "tests/vectors/nist" / filename)
            self.assertTrue(vectors)
            for bits, data, expected in vectors:
                with self.subTest(file=filename, bits=bits):
                    self.assertEqual(bits, len(data) * 8)
                    value = SHA256()
                    value.update(data)
                    self.assertEqual(value.hexdigest(), expected)
                    count += 1
        METRICS["nist_sha256_short_long_vectors"] = count

    def test_nist_monte_carlo(self):
        text = (ROOT / "tests/vectors/nist/SHA256Monte.rsp").read_text()
        seed = bytes.fromhex(re.search(r"Seed = ([0-9a-fA-F]+)", text)[1])
        expected = re.findall(r"COUNT = (\d+)\s+MD = ([0-9a-fA-F]+)", text)
        self.assertEqual(len(expected), 100)
        for count, answer in expected:
            a = b = c = seed
            for _ in range(1000):
                value = SHA256()
                value.update(a + b + c)
                a, b, c = b, c, value.digest()
            self.assertEqual(c.hex(), answer.lower(), count)
            seed = c
        METRICS["nist_sha256_monte_outer_rounds"] = len(expected)

    def test_boundaries_chunks_copy_and_repeat_digest(self):
        for length in (0, 1, 2, 55, 56, 57, 63, 64, 65, 119, 120, 127, 128, 129, 1025):
            data = bytes(i % 251 for i in range(length))
            expected = hashlib.sha256(data).digest()
            for chunk in (1, 7, 55, 64, 65, 8192):
                value = SHA256()
                for pos in range(0, length, chunk):
                    self.assertIsNone(value.update(data[pos:pos + chunk]))
                self.assertEqual(value.digest(), expected)
                self.assertEqual(value.digest(), expected)
                self.assertEqual(value.hexdigest(), expected.hex())
                clone = value.copy()
                value.update(b"suffix")
                self.assertEqual(value.digest(), hashlib.sha256(data + b"suffix").digest())
                self.assertEqual(clone.digest(), expected)

    def test_types_length_limit_and_bounded_tail(self):
        value = SHA256()
        for invalid in (None, "abc", bytearray(b"abc"), memoryview(b"abc")):
            with self.assertRaises(TypeError):
                value.update(invalid)
        value.update(b"x" * 10000)
        self.assertLess(len(value._buffer), 64)
        self.assertEqual(len(value._state), 8)
        self.assertRegex(value.hexdigest(), r"^[0-9a-f]{64}$")
        value._count = ((1 << 64) - 1) // 8
        before = value.copy()
        with self.assertRaises(ValueError):
            value.update(b"x")
        self.assertEqual(value._count, before._count)
        self.assertEqual(value._state, before._state)
