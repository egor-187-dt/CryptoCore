"""HMAC CLI generation, tamper rejection and filesystem failure behaviour."""
import contextlib
import hmac
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cryptocore.dgst import main
from tests.support import METRICS, ROOT, run_cli


class HMACCLITests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.source = self.root / "сообщение с пробелами.bin"
        self.output = self.root / "result.mac"
        self.source.write_bytes(bytes(range(256)) + b"\r\n\x00\xff")
        self.key = bytes(range(16))

    def args(self, key=None):
        return ["dgst", "--algorithm", "sha256", "--hmac", "--key",
                self.key.hex() if key is None else key, "--input", str(self.source)]

    def record(self, key=None):
        key = self.key if key is None else key
        return f"{hmac.digest(key, self.source.read_bytes(), 'sha256').hex()} {self.source}\n".encode("utf-8")

    def invoke_main(self, arguments):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main(arguments[1:])
        return code, stdout.getvalue(), stderr.getvalue()

    def test_rfc_file_stdout_and_output_format(self):
        case = json.loads((ROOT / "tests/vectors/rfc4231_hmac_sha256.json").read_text())["cases"][0]
        self.source.write_bytes(bytes.fromhex(case["data_hex"]))
        args = self.args(case["key_hex"])
        expected = f"{case['expected_hex']} {self.source}\n".encode("utf-8")
        result = run_cli(*args)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, expected, b""))
        result = run_cli(*args, "--output", str(self.output))
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))
        self.assertEqual(self.output.read_bytes(), expected)
        METRICS["hmac_rfc_file_cli"] = "PASSED"

    def test_key_lengths_empty_file_and_implicit_sha256(self):
        cases = 0
        for length in (0, 1, 16, 64, 100, 131):
            key = bytes(range(length))
            for data in (b"", b"binary\x00\xff\r\n"):
                self.source.write_bytes(data)
                args = self.args(key.hex().upper())
                if length == 16:
                    del args[1:3]  # Required S5 TEST-2 command omits --algorithm.
                result = run_cli(*args)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, self.record(key), b""))
                cases += 1
        METRICS["hmac_cli_key_message_cases"] = cases

    def test_generate_then_verify_and_flexible_record(self):
        result = run_cli(*self.args(), "--output", str(self.output))
        self.assertEqual(result.returncode, 0, result.stderr)
        args = self.args()
        del args[1:3]
        for content in (self.output.read_bytes(), self.record().split()[0],
                        b"\xef\xbb\xbf \t" + self.record().split()[0].upper() + b"\t ignored-file-name\r\n"):
            self.output.write_bytes(content)
            result = run_cli(*args, "--verify", str(self.output))
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (0, b"[OK] HMAC verification successful\n", b""))
            self.assertEqual(self.output.read_bytes(), content)
        METRICS["hmac_successful_verification"] = True

    def test_one_bit_file_tamper_is_rejected(self):
        self.output.write_bytes(self.record())
        original = self.source.read_bytes()
        self.source.write_bytes(bytes([original[0] ^ 1]) + original[1:])
        result = run_cli(*self.args(), "--verify", str(self.output))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"HMAC verification failed", result.stderr)
        METRICS["hmac_one_bit_tamper_rejected"] = True

    def test_wrong_key_and_corrupted_tag_are_rejected(self):
        self.output.write_bytes(self.record())
        wrong_key = bytes([self.key[0] ^ 1]) + self.key[1:]
        result = run_cli(*self.args(wrong_key.hex()), "--verify", str(self.output))
        self.assertEqual((result.returncode, result.stdout), (1, b""))
        self.assertIn(b"HMAC verification failed", result.stderr)
        tag, path = self.record().split(b" ", 1)
        tag = (b"0" if tag[:1] != b"0" else b"1") + tag[1:]
        corrupted = tag + b" " + path
        self.output.write_bytes(corrupted)
        result = run_cli(*self.args(), "--verify", str(self.output))
        self.assertEqual((result.returncode, result.stdout), (1, b""))
        self.assertIn(b"HMAC verification failed", result.stderr)
        self.assertEqual(self.output.read_bytes(), corrupted)
        METRICS["hmac_wrong_key_rejected"] = True
        METRICS["hmac_corrupted_tag_rejected"] = True

    def test_invalid_arguments_preserve_output_and_do_not_echo_key(self):
        valid = self.args()
        invalid = [valid[:4] + valid[6:],
                   [*valid[:2], "sha3-256", *valid[3:]],
                   ["dgst", "--algorithm", "sha256", "--key", self.key.hex(), "--input", str(self.source)],
                   ["dgst", "--algorithm", "sha256", "--input", str(self.source), "--verify", str(self.output)]]
        for value in ("0", "gg", "0x12", "aa bb", "not-a-secret-key"):
            invalid.append(self.args(value))
        for flag in ("--iv", "--mode", "--aad"):
            invalid.append(valid + [flag, "00"])
        for flag in ("--encrypt", "--decrypt", "--cmac"):
            invalid.append(valid + [flag])
        self.output.write_bytes(b"KEEP")
        original = self.source.read_bytes()
        for args in invalid:
            with self.subTest(args=args):
                result = run_cli(*args, "--output", str(self.output))
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertNotIn(self.key.hex().encode(), result.stderr)
                self.assertEqual(self.output.read_bytes(), b"KEEP")
                self.assertEqual(self.source.read_bytes(), original)
        result = run_cli(*valid, "--output", str(self.output), "--verify", str(self.output))
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.output.read_bytes(), b"KEEP")
        METRICS["hmac_invalid_cli_cases"] = len(invalid) + 1

    def test_missing_files_directories_and_output_aliases(self):
        original = self.source.read_bytes()
        self.output.write_bytes(b"KEEP")
        args = self.args()
        args[-1] = str(self.root / "missing")
        for command in (args + ["--output", str(self.output)],
                        self.args() + ["--verify", str(self.root / "missing")],
                        self.args() + ["--verify", str(self.root)],
                        self.args() + ["--output", str(self.source)],
                        self.args() + ["--output", str(self.root / "missing" / "result")]):
            result = run_cli(*command)
            self.assertEqual((result.returncode, result.stdout), (1, b""))
            self.assertTrue(result.stderr)
            self.assertEqual(self.output.read_bytes(), b"KEEP")
            self.assertEqual(self.source.read_bytes(), original)
        alias = self.root / "hardlink.bin"
        alias.hardlink_to(self.source)
        result = run_cli(*self.args(), "--output", str(alias))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.source.read_bytes(), original)

    def test_malformed_or_oversized_expected_mac(self):
        for invalid in (b"", b" \t\r\n", b"0" * 32, b"0" * 63, b"0" * 65,
                        b"g" * 64, b"\xff", b"0" * (1024 * 1024 + 1)):
            self.output.write_bytes(invalid)
            result = run_cli(*self.args(), "--verify", str(self.output))
            self.assertEqual((result.returncode, result.stdout), (1, b""))
            self.assertTrue(result.stderr)
            self.assertEqual(self.output.read_bytes(), invalid)
        # An explicitly empty pathname must fail, never turn verification into generation.
        result = run_cli(*self.args(), "--verify", "")
        self.assertEqual((result.returncode, result.stdout), (1, b""))

    def test_stdin_and_multiple_real_file_chunks(self):
        data = bytes(range(256)) * 256 + b"x"
        self.source.write_bytes(data)
        result = run_cli(*self.args())
        self.assertEqual((result.returncode, result.stdout), (0, self.record()))
        with patch("sys.stdin", type("Input", (), {"buffer": io.BytesIO(data)})()):
            args = self.args()
            args[-1] = "-"
            code, stdout, stderr = self.invoke_main(args)
        self.assertEqual((code, stdout, stderr), (0, f"{hmac.digest(self.key, data, 'sha256').hex()} -\n", ""))
        METRICS["hmac_cli_streaming_bytes"] = len(data)

    def test_partial_read_and_publish_failures_preserve_output(self):
        self.output.write_bytes(b"KEEP")
        args = self.args() + ["--output", str(self.output)]
        original_open = Path.open

        class BrokenReader(io.BytesIO):
            def read(self, size=-1):
                if self.tell():
                    raise PermissionError("injected read failure")
                return super().read(3)

        def open_input(path, *a, **kw):
            if path == self.source:
                return BrokenReader(b"abcdef")
            return original_open(path, *a, **kw)

        with patch("cryptocore.digest_io.Path.open", new=open_input):
            self.assertEqual(self.invoke_main(args)[0], 1)
        for target in ("os.fsync", "os.replace"):
            with patch("cryptocore.digest_io." + target, side_effect=OSError("injected publish failure")):
                self.assertEqual(self.invoke_main(args)[0], 1)
            self.assertEqual(self.output.read_bytes(), b"KEEP")
            self.assertFalse(list(self.root.glob(".cryptocore-*.tmp")))
        self.assertEqual(self.output.read_bytes(), b"KEEP")
        self.assertEqual(self.source.read_bytes(), bytes(range(256)) + b"\r\n\x00\xff")
