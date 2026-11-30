"""Real installed console entry point; independent expected bytes."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cryptocore import csprng, cli, derive, kdf_io
from tests.support import ROOT, METRICS, run_cli


class DeriveCLITests(unittest.TestCase):
    def invoke(self, *args): return run_cli("derive", *args)

    def test_defaults_execute_100000_iterations_and_32_bytes(self):
        result = self.invoke("--password", "public-default-fixture", "--salt", "00112233445566778899aabbccddeeff")
        expected = hashlib.pbkdf2_hmac("sha256", b"public-default-fixture", bytes.fromhex("00112233445566778899aabbccddeeff"), 100000, 32)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, expected.hex().encode() + b"  00112233445566778899aabbccddeeff\n")
        self.assertEqual(result.stderr, b"")

    def test_unicode_special_password_and_strict_uppercase_salt(self):
        password = '\u043f\u0430\u0440\u043e\u043b\u044c \U0001f510 $ & ! " \\ \u00e9'
        result = self.invoke("--password", password, "--salt", "00AbFF", "--iterations", "2", "--length", "65", "--algorithm", "pbkdf2")
        expected = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex("00abff"), 2, 65)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, f"{expected.hex()}  00abff\n".encode())

    def test_empty_password_and_explicit_empty_salt(self):
        result = self.invoke("--password=", "--salt=", "--iterations", "1", "--length", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, hashlib.pbkdf2_hmac("sha256", b"", b"", 1, 1).hex().encode() + b"  \n")

    def test_real_1000_random_salts_and_automatic_cli_integration(self):
        salts = [csprng.generate_random_bytes(16) for _ in range(1000)]
        self.assertTrue(all(len(s) == 16 for s in salts))
        self.assertEqual(len(set(salts)), 1000)
        automatic = []
        for _ in range(3):
            result = self.invoke("--password", "public-salt-fixture", "--iterations", "2")
            self.assertEqual(result.returncode, 0, result.stderr)
            key_hex, salt_hex = result.stdout.decode().rstrip("\n").split("  ")
            salt = bytes.fromhex(salt_hex); automatic.append(salt)
            self.assertEqual(len(salt), 16)
            self.assertEqual(bytes.fromhex(key_hex), hashlib.pbkdf2_hmac("sha256", b"public-salt-fixture", salt, 2, 32))
        self.assertEqual(len(set(automatic)), 3)
        METRICS["s7_salts"] = {"actual_generations": 1000, "bytes_each": 16, "unique": 1000, "cli_derivations": 3,
                               "interpretation": "Empirical sample only; not proof of collision impossibility"}

    def test_binary_output_only_key_and_stdout_retained(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "key.bin"
            dest.write_bytes(b"PREVIOUS")
            result = self.invoke("--password", "public-output", "--salt", "00112233", "--iterations", "2", "--length", "33", "--output", str(dest))
            expected = hashlib.pbkdf2_hmac("sha256", b"public-output", bytes.fromhex("00112233"), 2, 33)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(dest.read_bytes(), expected)
            self.assertEqual(result.stdout, f"{expected.hex()}  00112233\n".encode())
            self.assertEqual(list(Path(folder).iterdir()), [dest])

    def test_invalid_arguments_and_no_password_echo(self):
        base = ["--password", "DO_NOT_ECHO_PUBLIC_SENTINEL", "--iterations", "1"]
        cases = [["--salt", s] for s in ("0", "0x12", "zz", "00 11", "00\t11", "-aa")]
        cases += [["--iterations", n] for n in ("0", "-1", "1000001", "2000000", "1.5", "secret")]
        cases += [["--length", n] for n in ("0", "-1", str(((1 << 32) - 1) * 32 + 1), "x")]
        cases += [["--algorithm", "sha1"], ["--output="], ["--password-file", "DO_NOT_ECHO_PUBLIC_SENTINEL"], ["--password-env", "X"], ["unexpected-password"]]
        for args in cases:
            with self.subTest(args=args):
                result = self.invoke(*base, *args)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertNotIn(b"DO_NOT_ECHO_PUBLIC_SENTINEL", result.stderr)
                self.assertNotIn(b"unexpected-password", result.stderr)
        missing = self.invoke("--salt", "00")
        self.assertEqual(missing.returncode, 2)
        parser = derive.build_parser()
        self.assertEqual(parser.parse_args(["--password", "p", "--iterations", "1000000"]).iterations, 1000000)

    def test_filesystem_failures_preserve_existing_data_and_no_success_stdout(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); marker = root / "KEEP"; marker.write_bytes(b"ORIGINAL")
            for target in (root / "missing/key.bin", root):
                result = self.invoke("--password", "p", "--salt=", "--iterations", "1", "--output", str(target))
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(marker.read_bytes(), b"ORIGINAL")
                self.assertEqual(list(root.iterdir()), [marker])

    def test_injected_write_sync_replace_failures_and_cleanup(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "key.bin"; target.write_bytes(b"ORIGINAL")
            for operation in ("fsync", "replace"):
                with self.subTest(operation=operation), patch.object(kdf_io.os, operation, side_effect=OSError("injected")):
                    with self.assertRaises(OSError): kdf_io.publish_key(str(target), b"new key")
                self.assertEqual(target.read_bytes(), b"ORIGINAL")
                self.assertEqual(list(Path(folder).iterdir()), [target])
            with patch.object(kdf_io.tempfile, "NamedTemporaryFile", side_effect=OSError("no permission")):
                with self.assertRaises(OSError): kdf_io.publish_key(str(target), b"new key")
            self.assertEqual(target.read_bytes(), b"ORIGINAL")
            factory = kdf_io.tempfile.NamedTemporaryFile
            class ShortWriter:
                def __init__(self, *args, **kwargs): self.stream = factory(*args, **kwargs)
                def __enter__(self): self.stream.__enter__(); return self
                def __exit__(self, *args): return self.stream.__exit__(*args)
                def __getattr__(self, name): return getattr(self.stream, name)
                def write(self, data): return self.stream.write(data[:-1])
            with patch.object(kdf_io.tempfile, "NamedTemporaryFile", ShortWriter):
                with self.assertRaises(OSError): kdf_io.publish_key(str(target), b"partial must fail")
            self.assertEqual(target.read_bytes(), b"ORIGINAL")
            self.assertEqual(list(Path(folder).iterdir()), [target])

    def test_secret_reference_release_and_operational_failures(self):
        arguments = ["derive", "--password", "public-test", "--salt=", "--iterations", "1"]
        original = list(arguments)
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(cli.main(arguments), 0)
        self.assertEqual(arguments, original)
        for error in (MemoryError(), OSError("PUBLIC_SENTINEL")):
            with patch.object(derive, "pbkdf2_hmac_sha256", side_effect=error):
                stdout, stderr = io.StringIO(), io.StringIO()
                owned = original[1:]
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr): code = derive.main(owned)
                self.assertEqual(code, 1); self.assertEqual(stdout.getvalue(), "")
                self.assertNotIn("PUBLIC_SENTINEL", stderr.getvalue()); self.assertEqual(owned, [])
        with patch.object(derive.csprng, "generate_random_bytes", side_effect=OSError("rng failed")):
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(derive.main(["--password", "p", "--iterations", "1"]), 1)
