"""EtM independent canonical-MAC oracle and authentication failure properties."""
import hmac
import unittest
from unittest.mock import patch

from Crypto.Cipher import AES
from cryptocore.aead import AuthenticationError
from cryptocore.aead.encrypt_then_mac import EncryptThenMAC, DOMAIN, canonical_parts
from cryptocore.modes import MODE_NAMES
from tests.support import KEY, METRICS

KM = bytes(range(32, 64))


class EtMTests(unittest.TestCase):
    def test_all_modes_empty_and_boundary_messages(self):
        cases = 0
        for mode in MODE_NAMES:
            iv = b"" if mode == "ecb" else bytes(range(16))
            ctx = EncryptThenMAC(KEY, KM, mode)
            for size in (0, 1, 15, 16, 17, 32, 65, 1025):
                plaintext = bytes(i % 251 for i in range(size)); aad = bytes(range(size % 19))
                result = ctx.encrypt(plaintext, iv, aad)
                ciphertext = result[:-32]
                # Construct the expected encoding independently, without calling canonical_parts.
                encoded = DOMAIN + bytes((MODE_NAMES.index(mode) + 1, len(iv))) + iv
                encoded += len(ciphertext).to_bytes(8) + ciphertext + len(aad).to_bytes(8) + aad
                self.assertEqual(result[-32:], hmac.digest(KM, encoded, "sha256"))
                self.assertEqual(ctx.decrypt(result, iv, aad), plaintext)
                if mode == "ctr":
                    oracle = AES.new(KEY, AES.MODE_CTR, nonce=b"", initial_value=int.from_bytes(iv))
                    self.assertEqual(ciphertext, oracle.encrypt(plaintext))
                cases += 1
        METRICS["etm_mode_message_cases"] = cases

    def test_tampering_and_no_decrypt_before_mac(self):
        iv, aad = bytes(16), b"associated"
        ctx = EncryptThenMAC(KEY, KM)
        result = ctx.encrypt(b"secret message", iv, aad)
        attempts = 0
        for which, data in enumerate((result, iv, aad)):
            for bit in range(len(data) * 8):
                changed = bytearray(data); changed[bit // 8] ^= 1 << (bit % 8)
                args = [result, iv, aad]; args[which] = bytes(changed)
                with patch("cryptocore.aead.encrypt_then_mac.create_context") as factory:
                    with self.assertRaises(AuthenticationError): ctx.decrypt(*args)
                    factory.assert_not_called()
                attempts += 1
        for short in (b"", result[:1], result[:31], result[:-1]):
            with self.assertRaises(AuthenticationError): ctx.decrypt(short, iv, aad)
        with self.assertRaises(AuthenticationError): EncryptThenMAC(KEY, bytes(32)).decrypt(result, iv, aad)
        with self.assertRaises(AuthenticationError): EncryptThenMAC(bytes(16), bytes(32)).decrypt(result, iv, aad)
        with self.assertRaises(AuthenticationError): EncryptThenMAC(KEY, KM, "ofb").decrypt(result, iv, aad)
        METRICS["etm_bit_tamper_rejections"] = attempts

    def test_unambiguous_boundaries_and_independent_key_contract(self):
        iv = bytes(16)
        first = b"".join(canonical_parts("ctr", iv, b"a", b"bc"))
        second = b"".join(canonical_parts("ctr", iv, b"ab", b"c"))
        self.assertNotEqual(first, second)
        ctx = EncryptThenMAC(KEY, KM)
        result = ctx.encrypt(b"message", iv, b"bc")
        with self.assertRaises(AuthenticationError): ctx.decrypt(result[:-33] + result[-32:], iv, result[-33:-32] + b"bc")
        for ke, km in ((KEY, KEY), (KEY, b""), (bytes(32), KM), (KEY, "bad")):
            with self.assertRaises(ValueError): EncryptThenMAC(ke, km)
        for iv in (b"", bytes(15), bytes(17)):
            with self.assertRaises(ValueError): ctx.encrypt(b"", iv)
        # Ordinary EtM is not key committing: wrong Ke alone is not authenticated.
        result = ctx.encrypt(b"message", bytes(16))
        wrong = EncryptThenMAC(bytes(16), KM).decrypt(result, bytes(16))
        self.assertNotEqual(wrong, b"message")
        METRICS["etm_wrong_encryption_key_only"] = "Valid MAC can pass with wrong Ke; documented inherent non-key-commitment, not claimed rejection"
