"""Actual OpenSSL kdf subprocesses; all password/salt data here are public."""
import hashlib
import subprocess
import unittest

from cryptocore.kdf import pbkdf2_hmac_sha256
from tests.support import METRICS, openssl_path


class OpenSSLKDFTests(unittest.TestCase):
    def test_real_openssl_binary_pbkdf2_sha256(self):
        executable = openssl_path()
        self.assertIsNotNone(executable, "Required real OpenSSL unavailable")
        version = subprocess.run([executable, "version"], capture_output=True, check=True)
        help_result = subprocess.run([executable, "kdf", "-help"], capture_output=True, check=True)
        records = []
        # pkcs5:1 is a local test-vector compatibility profile, not global config.
        cases = [(b"password", b"salt", 2, 32), (b"\x00\xff\x80P", b"\xff\x00S", 3, 65),
                 (b"long" * 40, bytes(range(16)), 10, 33), (b"", b"", 1, 1)]
        for password, salt, count, length in cases:
            command = [executable, "kdf", "-provider", "default", "-keylen", str(length), "-binary", "-digest", "SHA256",
                       "-kdfopt", "hexpass:" + password.hex(), "-kdfopt", "hexsalt:" + salt.hex(),
                       "-kdfopt", "iter:" + str(count), "-kdfopt", "pkcs5:1", "PBKDF2"]
            reference = subprocess.run(command, capture_output=True, timeout=30)
            self.assertEqual(reference.returncode, 0, reference.stderr)
            actual = pbkdf2_hmac_sha256(password, salt, count, length)
            self.assertEqual(len(reference.stdout), length)
            self.assertEqual(actual, reference.stdout)
            self.assertEqual(actual, hashlib.pbkdf2_hmac("sha256", password, salt, count, length))
            records.append({"command": command, "exit_code": reference.returncode, "public_test_fixtures": True,
                            "password_hex": password.hex(), "salt_hex": salt.hex(), "iterations": count, "dklen": length,
                            "openssl_key_hex": reference.stdout.hex(), "own_key_hex": actual.hex(), "matches": True})
        METRICS["s7_openssl"] = {"version": version.stdout.decode().strip(), "executable": executable,
                                 "kdf_help": (help_result.stdout + help_result.stderr).decode(), "cases": records,
                                 "profile": "Explicit default provider, SHA256, pkcs5:1 for short public test vectors; no global changes"}
