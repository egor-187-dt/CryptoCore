"""NIST byte-oriented SHA3-256 vectors and sponge/rate boundaries."""
import hashlib
import re
import unittest

from cryptocore.hash.sha3_256 import SHA3_256
from tests.support import ROOT, METRICS
from tests.unit.test_s4_sha256 import messages


class SHA3Tests(unittest.TestCase):
    def test_nist_all_short_and_long_messages(self):
        count = 0
        for filename in ("SHA3_256ShortMsg.rsp", "SHA3_256LongMsg.rsp"):
            vectors = messages(ROOT / "tests/vectors/nist" / filename)
            self.assertTrue(vectors)
            for bits, data, expected in vectors:
                with self.subTest(file=filename, bits=bits):
                    self.assertEqual(bits, len(data) * 8)
                    value = SHA3_256()
                    value.update(data)
                    self.assertEqual(value.hexdigest(), expected)
                    count += 1
        METRICS["nist_sha3_256_short_long_vectors"] = count

    def test_nist_monte_carlo(self):
        text = (ROOT / "tests/vectors/nist/SHA3_256Monte.rsp").read_text()
        seed = bytes.fromhex(re.search(r"Seed = ([0-9a-fA-F]+)", text)[1])
        expected = re.findall(r"COUNT = (\d+)\s+MD = ([0-9a-fA-F]+)", text)
        self.assertEqual(len(expected), 100)
        for count, answer in expected:
            for _ in range(1000):
                value = SHA3_256()
                value.update(seed)
                seed = value.digest()
            self.assertEqual(seed.hex(), answer.lower(), count)
        METRICS["nist_sha3_256_monte_outer_rounds"] = len(expected)

    def test_rate_boundaries_and_digest_snapshots(self):
        for length in (0, 1, 2, 63, 64, 135, 136, 137, 271, 272, 273, 1025):
            data = bytes(i % 251 for i in range(length))
            for chunk in (1, 7, 64, 135, 136, 137, 8192):
                value = SHA3_256()
                for pos in range(0, length, chunk):
                    self.assertIsNone(value.update(data[pos:pos + chunk]))
                expected = hashlib.sha3_256(data).digest()
                self.assertEqual(value.digest(), expected)
                self.assertEqual(value.digest(), expected)
                self.assertEqual(value.hexdigest(), expected.hex())
                clone = value.copy()
                value.update(b"suffix")
                self.assertEqual(value.digest(), hashlib.sha3_256(data + b"suffix").digest())
                self.assertEqual(clone.digest(), expected)

    def test_types_state_and_domain_separation(self):
        value = SHA3_256()
        for data in (None, "abc", bytearray(b"abc"), memoryview(b"abc")):
            with self.assertRaises(TypeError):
                value.update(data)
        value.update(bytes(10000))
        self.assertLess(len(value._buffer), 136)
        self.assertEqual(len(value._state), 25)
        self.assertRegex(value.hexdigest(), r"^[0-9a-f]{64}$")
        # The official empty SHA3 vector differs from Keccak-256's padding.
        self.assertEqual(SHA3_256().hexdigest(), hashlib.sha3_256(b"").hexdigest())
