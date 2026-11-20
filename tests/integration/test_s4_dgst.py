"""Actual dgst CLI records, binary stdin, system oracles and atomic errors."""
from contextlib import redirect_stderr, redirect_stdout
import ctypes
from ctypes import wintypes
import hashlib
import io
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from cryptocore.dgst import main
from cryptocore.digest_io import check_output_path, digest_input, publish_text
from cryptocore.hash.sha256 import SHA256
from tests.support import CLI, ROOT, METRICS, openssl_path, run_cli, sha3sum_command


class DigestCLITests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="CryptoCore hash кириллица ")
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.source = self.root / "вход файл.bin"
        self.output = self.root / "результат.txt"
        self.source.write_bytes(bytes(range(256)) + b"tail\x00\xff")

    def args(self, algorithm="sha256"):
        return ["dgst", "--algorithm", algorithm, "--input", str(self.source)]

    def test_actual_cli_stdout_output_binary_and_empty(self):
        for algorithm, reference in (("sha256", hashlib.sha256), ("sha3-256", hashlib.sha3_256)):
            # Include a real file crossing the default 65536-byte CLI read size.
            for data in (b"", self.source.read_bytes(), "Привет, мир!".encode(), bytes(range(256))*256+b"x"):
                self.source.write_bytes(data)
                expected = f"{reference(data).hexdigest()}  {self.source}\n".encode("utf-8")
                result = run_cli(*self.args(algorithm))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, expected)
                self.assertEqual(result.stderr, b"")
                result = run_cli(*(self.args(algorithm) + ["--output", str(self.output)]))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(self.output.read_bytes(), expected)

    def test_stdin_both_algorithms(self):
        data = bytes(range(256)) + b"\0\xff"
        for algorithm, reference in (("sha256", hashlib.sha256), ("sha3-256", hashlib.sha3_256)):
            result = subprocess.run([str(CLI), "dgst", "--algorithm", algorithm, "--input", "-"],
                                    input=data, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, (reference(data).hexdigest() + "  -\n").encode())

    def test_invalid_cli_and_forbidden_encryption_flags(self):
        for extra in (["--key", "00112233445566778899aabbccddeeff"], ["--iv", "00"*16],
                      ["--mode", "ecb"], ["--encrypt"], ["--decrypt"], ["--aad", "aa"],
                      ["--algorithm", "blake2"], ["--unknown"]):
            result = run_cli(*(self.args() + extra))
            self.assertEqual(result.returncode, 2, extra[0])
            self.assertTrue(result.stderr)
            self.assertEqual(result.stdout, b"")
            if extra[0] == "--key":
                self.assertNotIn(extra[1].encode(), result.stderr)
        for args in (["dgst"], ["dgst", "--algorithm", "sha256"],
                     ["dgst", "--input", str(self.source)]):
            self.assertEqual(run_cli(*args).returncode, 2)
        self.assertFalse(self.output.exists())

    def test_read_errors_preserve_output_and_do_not_publish_digest(self):
        self.output.write_bytes(b"KEEP")
        for source in (self.root / "missing", self.root):
            result = run_cli("dgst", "--algorithm", "sha256", "--input", str(source),
                             "--output", str(self.output))
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, b"")
            self.assertTrue(result.stderr)
            self.assertEqual(self.output.read_bytes(), b"KEEP")
        with patch("cryptocore.digest_io.Path.open", side_effect=PermissionError("read denied")):
            with redirect_stderr(io.StringIO()) as errors, redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main(self.args()[1:] + ["--output", str(self.output)]), 1)
                self.assertIn("read denied", errors.getvalue())
                self.assertEqual(output.getvalue(), "")
        self.assertEqual(self.output.read_bytes(), b"KEEP")

    def test_output_failures_and_aliases_preserve_files(self):
        self.output.write_bytes(b"KEEP")
        for failure in ("tempfile.NamedTemporaryFile", "os.fsync", "os.replace"):
            with patch("cryptocore.digest_io." + failure, side_effect=OSError("disk failure")):
                with self.assertRaises(OSError):
                    publish_text(str(self.output), "new digest\n")
            self.assertEqual(self.output.read_bytes(), b"KEEP")
            self.assertEqual(list(self.root.glob(".cryptocore-*.tmp")), [])
        original_temporary = tempfile.NamedTemporaryFile

        class PartialWrite:
            def __init__(self, stream): self.stream = stream
            def __getattr__(self, name): return getattr(self.stream, name)
            def __enter__(self):
                self.stream.__enter__()
                return self
            def __exit__(self, *args): return self.stream.__exit__(*args)
            def write(self, text):
                self.stream.write(text[:3])
                raise OSError("partial text write")

        with patch("cryptocore.digest_io.tempfile.NamedTemporaryFile",
                   side_effect=lambda *a, **kw: PartialWrite(original_temporary(*a, **kw))):
            with self.assertRaisesRegex(OSError, "partial text"):
                publish_text(str(self.output), "new digest\n")
        self.assertEqual(self.output.read_bytes(), b"KEEP")
        self.assertEqual(list(self.root.glob(".cryptocore-*.tmp")), [])
        original = self.source.read_bytes()
        for output in (self.source, self.root / "missing" / "out", self.root):
            result = run_cli(*(self.args() + ["--output", str(output)]))
            self.assertEqual(result.returncode, 1)
        alias = self.root / "hardlink"
        os.link(self.source, alias)
        with self.assertRaises(ValueError):
            check_output_path(str(self.source), str(alias))
        self.assertEqual(self.source.read_bytes(), original)

    @unittest.skipUnless(os.name == "nt", "Windows sharing semantics")
    def test_windows_locked_digest_files(self):
        self.output.write_bytes(b"KEEP")
        original = self.source.read_bytes()
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateFileW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                      wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
        kernel.CreateFileW.restype = wintypes.HANDLE
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        kernel.CloseHandle.restype = wintypes.BOOL
        for locked in (self.source, self.output):
            handle = kernel.CreateFileW(str(locked), 0x80000000, 0, None, 3, 0x80, None)
            self.assertNotEqual(handle, wintypes.HANDLE(-1).value, ctypes.get_last_error())
            try:
                result = run_cli(*(self.args() + ["--output", str(self.output)]))
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stdout, b"")
                self.assertTrue(result.stderr)
            finally:
                kernel.CloseHandle(handle)
            self.assertEqual(self.source.read_bytes(), original)
            self.assertEqual(self.output.read_bytes(), b"KEEP")
            self.assertEqual(list(self.root.glob(".cryptocore-*.tmp")), [])

    def test_stream_reads_are_bounded_and_partial_read_error(self):
        data = self.source.read_bytes()
        original_open = Path.open
        sizes = []

        class Reader:
            def __init__(self, fail=False):
                self.stream = io.BytesIO(data)
                self.fail = fail
                self.calls = 0
            def __enter__(self): return self
            def __exit__(self, *args): self.stream.close()
            def read(self, size):
                sizes.append(size)
                self.calls += 1
                if self.fail and self.calls == 2:
                    raise OSError("midstream read failure")
                return self.stream.read(size)
        with patch("cryptocore.digest_io.Path.open", return_value=Reader()):
            self.assertEqual(digest_input(str(self.source), SHA256(), chunk_size=17), hashlib.sha256(data).digest())
        self.assertTrue(sizes and set(sizes) == {17})
        with patch("cryptocore.digest_io.Path.open", return_value=Reader(True)):
            with self.assertRaisesRegex(OSError, "midstream"):
                digest_input(str(self.source), SHA256(), chunk_size=17)
        for size in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                digest_input(str(self.source), SHA256(), chunk_size=size)


class HashSystemCompatibilityTests(unittest.TestCase):
    def test_real_sha3sum(self):
        command = sha3sum_command()
        if command is None:
            self.skipTest("Original external sha3sum unavailable")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "binary.bin"
            for data in (b"", b"abc", bytes(range(256))*3, b"\r\n\x00\xff\r\n"):
                path.write_bytes(data)
                # Explicit binary mode preserves CR/LF on native Windows Perl.
                external = subprocess.run(command + ["-a", "256", "-b", path.as_posix()],
                                          capture_output=True, check=True, timeout=30,
                                          env={**os.environ, "LC_ALL": "C", "LC_CTYPE": "C", "LANG": "C"})
                own = run_cli("dgst", "--algorithm", "sha3-256", "--input", path.as_posix())
                self.assertEqual(own.returncode, 0, own.stderr)
                self.assertEqual(external.stdout.split()[0], own.stdout.split()[0])
        METRICS["original_sha3sum_compatibility_cases"] = 4

    def test_real_sha256sum(self):
        tool = Path("C:/Program Files/Git/usr/bin/sha256sum.exe")
        if not tool.is_file():
            self.skipTest("sha256sum executable unavailable")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "binary.bin"
            for data in (b"", b"abc", bytes(range(256))*3):
                path.write_bytes(data)
                # Forward slashes avoid GNU's backslash-filename escape marker;
                # both programs receive the same valid Windows input spelling.
                expected = subprocess.run([str(tool), path.as_posix()], capture_output=True, check=True)
                actual = run_cli("dgst", "--algorithm", "sha256", "--input", path.as_posix())
                self.assertEqual(actual.returncode, 0, actual.stderr)
                # GNU on Windows marks binary input with '*'; m4 prescribes
                # two spaces. The digest must agree; exact CryptoCore output
                # formatting is checked separately by DigestCLITests.
                self.assertEqual(actual.stdout.split()[0], expected.stdout.split()[0])
        METRICS["sha256sum_compatibility_cases"] = 3

    def test_real_openssl_sha3_256(self):
        tool = openssl_path()
        if tool is None:
            self.skipTest("OpenSSL unavailable for independent SHA3 check")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "binary.bin"
            for data in (b"", b"abc", bytes(range(256))*3):
                path.write_bytes(data)
                expected = subprocess.run([tool, "dgst", "-sha3-256", str(path)], capture_output=True, check=True)
                actual = run_cli("dgst", "--algorithm", "sha3-256", "--input", str(path))
                self.assertEqual(actual.returncode, 0, actual.stderr)
                self.assertEqual(actual.stdout.split()[0], expected.stdout.split()[-1])
        METRICS["openssl_sha3_256_compatibility_cases"] = 3
