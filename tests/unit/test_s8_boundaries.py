"""Additional security-relevant rejection paths found in the coverage review."""
import contextlib
import hashlib
import hmac
import io
import unittest
from unittest.mock import patch

from cryptocore import cli, derive
from cryptocore.aead import AuthenticationError
from cryptocore.aead.encrypt_then_mac import EncryptThenMAC, canonical_parts
from cryptocore.aead.file_io import transform_gcm_file
from cryptocore.modes._common import xor_bytes
from cryptocore.modes.gcm import GCMDecryptor, GCMEncryptor, MAX_DATA_BYTES, gf_multiply
from tests.support import KEY


class FinalBoundaryTests(unittest.TestCase):
    def test_etm_invalid_types_modes_and_length_bounds(self):
        for args, error in ((("unknown", bytes(16), b"", b""), ValueError),
                            (("ctr", bytes(16), "ciphertext", b""), TypeError)):
            with self.subTest(args=args), self.assertRaises(error): list(canonical_parts(*args))
        with self.assertRaises(ValueError): EncryptThenMAC(KEY, bytes(32), "unknown")
        context = EncryptThenMAC(KEY, bytes(32))
        with self.assertRaises(TypeError): context.encrypt("not bytes", bytes(16))
        with self.assertRaises(TypeError): context.decrypt("not bytes", bytes(16))
        # Reduced public test limit triggers the real arithmetic guard without
        # allocating an impossible input or pretending to process large data.
        with patch("cryptocore.aead.encrypt_then_mac._MAX_HASH_BYTES", 64):
            with self.assertRaises(ValueError): list(canonical_parts("ctr", bytes(16), b"data", b"aad"))

    def test_authenticated_malformed_ecb_returns_authentication_error(self):
        mac_key = bytes(range(32)); malformed = b"\x01"
        encoded = b"".join(canonical_parts("ecb", b"", malformed, b"aad"))
        independent_tag = hmac.digest(mac_key, encoded, "sha256")
        context = EncryptThenMAC(KEY, mac_key, "ecb")
        with self.assertRaisesRegex(AuthenticationError, "^Authentication failed$"):
            context.decrypt(malformed + independent_tag, b"", b"aad")

    def test_gcm_file_nonce_validation_precedes_io(self):
        for nonce in (b"short", "not bytes", None):
            with self.subTest(nonce=nonce), self.assertRaises(ValueError):
                transform_gcm_file("missing", "unused", KEY, True, nonce)

    def test_gcm_aad_error_closes_snapshot_and_counter_guard_fails_closed(self):
        with GCMDecryptor(KEY, bytes(12)) as context:
            context.update(b"")
            with self.assertRaises(ValueError): context.update_aad(b"late aad")
            self.assertTrue(context._snapshot.closed)
            with self.assertRaises(ValueError): context.read()
        context = GCMEncryptor(KEY, bytes(12))
        context._auth._data_bytes = MAX_DATA_BYTES
        with self.assertRaises(ValueError): context.update(b"x")
        with self.assertRaises(ValueError): context.finalize()

    def test_invalid_field_elements_and_unequal_xor_operands(self):
        for x, y in ((-1, 0), (1 << 128, 0), (True, 1), (0, "1")):
            with self.subTest(x=x, y=y), self.assertRaises(ValueError): gf_multiply(x, y)
        with self.assertRaises(ValueError): xor_bytes(b"long", b"x")

    def test_derive_unencodable_password_has_no_secret_diagnostic(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = cli.main(["derive", "--password", "PUBLIC_SENTINEL_\ud800", "--salt=", "--iterations", "1"])
        self.assertEqual(code, 1); self.assertEqual(stdout.getvalue(), "")
        self.assertNotIn("PUBLIC_SENTINEL", stderr.getvalue())
        self.assertIn("UTF-8", stderr.getvalue())
        # Invalid programmatic argv types must also return an operation error.
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(derive.main(["--password", 123]), 1)
