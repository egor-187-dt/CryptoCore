"""Actual CLI, EVP interoperability, nonce generation, atomic failure and TOCTOU."""
from contextlib import redirect_stderr, redirect_stdout
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cryptocore.cli import main
from cryptocore.aead import AuthenticationError
from cryptocore.aead.file_io import transform_gcm_file
from cryptocore.modes.gcm import GCMDecryptor, encrypt, decrypt
from tests.openssl_evp import EVP
from tests.support import KEY, METRICS, command, run_cli


class GCMFileTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix="CryptoCore GCM ")
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.source, self.output, self.restored = (self.root / name for name in ("input.bin", "cipher.bin", "plain.bin"))
        self.source.write_bytes(bytes(range(256)) * 257 + b"\0\xff\r\n")

    def assert_clean(self):
        self.assertEqual(list(self.root.glob(".cryptocore-*.tmp")), [])

    def test_cli_roundtrip_explicit_nonce_and_openssl_both_directions(self):
        evp, cases = EVP(), 0
        for length in (0, 1, 15, 16, 17, 65537):
            data = bytes(i % 251 for i in range(length)); self.source.write_bytes(data)
            for aad in (b"", b"\0\xffheader"):
                result = run_cli(*command("gcm", True, self.source, self.output), "--aad", aad.hex())
                self.assertEqual((result.returncode, result.stdout), (0, b""), result.stderr)
                frame = self.output.read_bytes()
                self.assertEqual(len(frame), length + 28)
                self.assertEqual(evp.decrypt(KEY, frame[:12], frame[12:-16], frame[-16:], aad), data)
                result = run_cli(*command("gcm", False, self.output, self.restored), "--aad", aad.hex())
                self.assertEqual((result.returncode, result.stdout), (0, b""), result.stderr)
                self.assertEqual(self.restored.read_bytes(), data)
                # OpenSSL -> CryptoCore, prefix form and explicit --iv raw form.
                nonce = bytes(range(12)); ciphertext, tag = evp.encrypt(KEY, nonce, data, aad)
                for explicit in (False, True):
                    self.output.write_bytes((b"" if explicit else nonce) + ciphertext + tag)
                    args = command("gcm", False, self.output, self.restored) + ["--aad", aad.hex()]
                    if explicit: args += ["--iv", nonce.hex()]
                    result = run_cli(*args)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(self.restored.read_bytes(), data)
                cases += 1
        METRICS["gcm_cli_evp_both_direction_cases"] = cases
        self.assert_clean()

    def test_authentication_failures_preserve_output_and_hide_plaintext(self):
        data, nonce, aad = b"plaintext must not leak", bytes(range(12)), b"correct AAD"
        ciphertext, tag = encrypt(KEY, nonce, data, aad)
        frame = nonce + ciphertext + tag
        candidates = [frame[:cut] for cut in range(28)] + [frame[:-1], frame + b"x"]
        for offset in (0, 12, len(frame) - 1):
            altered = bytearray(frame); altered[offset] ^= 1; candidates.append(bytes(altered))
        for candidate in candidates:
            self.output.write_bytes(candidate)
            for exists in (False, True):
                if exists: self.restored.write_bytes(b"KEEP")
                else: self.restored.unlink(missing_ok=True)
                result = run_cli(*command("gcm", False, self.output, self.restored), "--aad", aad.hex())
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stdout, b"")
                self.assertIn(b"Authentication failed", result.stderr)
                self.assertNotIn(data, result.stderr)
                self.assertEqual(self.restored.read_bytes() if exists else self.restored.exists(), b"KEEP" if exists else False)
                self.assert_clean()
        self.output.write_bytes(frame)
        for key, changed_aad in ((KEY, b"wrong AAD"), (bytes(16), aad)):
            self.restored.write_bytes(b"KEEP")
            result = run_cli(*command("gcm", False, self.output, self.restored, key), "--aad", changed_aad.hex())
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, b"")
            self.assertEqual(self.restored.read_bytes(), b"KEEP")
        # C05 is deterministic; prefixed input + explicit nonce is not guessed.
        result = run_cli(*command("gcm", False, self.output, self.restored), "--iv", nonce.hex(), "--aad", aad.hex())
        self.assertEqual(result.returncode, 1)
        METRICS["gcm_cli_rejected_corrupt_frames"] = len(candidates) * 2

    def test_invalid_arguments_and_no_new_commands(self):
        base = command("gcm", True, self.source, self.output)
        cases = [base + ["--iv", bytes(12).hex()], base + ["--aad", "wrongaad123"],
                 base + ["--aad", "a"], base + ["--aad", "aa bb"], base + ["--nonce", "00"],
                 command("cbc", True, self.source, self.output) + ["--aad", ""],
                 command("gcm", False, self.source, self.output) + ["--iv", bytes(16).hex()],
                 command("gcm", False, self.source, self.output) + ["--iv", ""],
                 command("gcm", False, self.source, self.output) + ["--iv", "gg" * 12]]
        for args in cases:
            result = run_cli(*args)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertFalse(self.output.exists())
        METRICS["gcm_cli_invalid_argument_cases"] = len(cases)

    def test_1000_random_nonce_prefixes_and_generated_key(self):
        self.source.write_bytes(b"")
        nonces = set()
        # Real CLI workflow in-process: 1000 CSPRNG calls, file creations and tags.
        for _ in range(1000):
            self.assertEqual(main(command("gcm", True, self.source, self.output)), 0)
            frame = self.output.read_bytes()
            self.assertEqual(len(frame), 28)
            nonces.add(frame[:12])
        self.assertEqual(len(nonces), 1000)
        with patch("cryptocore.cli.csprng.generate_random_bytes", side_effect=[KEY, bytes(range(12))]) as random_bytes:
            stdout = io.StringIO()
            args = command("gcm", True, self.source, self.output)
            offset = args.index("--key"); del args[offset:offset+2]
            with redirect_stdout(stdout): self.assertEqual(main(args), 0)
            self.assertEqual([c.args[0] for c in random_bytes.call_args_list], [16, 12])
            self.assertIn(KEY.hex(), stdout.getvalue())
        METRICS["gcm_random_nonces"] = {"generated": 1000, "unique": len(nonces), "bytes_each": 12,
                                       "interpretation": "Empirical uniqueness only; no collision impossibility claim"}

    def test_no_output_temporary_before_tag_and_input_mutation_snapshot(self):
        original = self.source.read_bytes(); nonce = bytes(range(12))
        ciphertext, tag = encrypt(KEY, nonce, original)
        self.output.write_bytes(nonce + ciphertext + tag)
        real = GCMDecryptor.finalize

        def mutate_after_verify(context, expected):
            real(context, expected)
            self.output.write_bytes(b"attacker changed original input after authentication")

        with patch.object(GCMDecryptor, "finalize", mutate_after_verify):
            transform_gcm_file(self.output, self.restored, KEY, False, None)
        self.assertEqual(self.restored.read_bytes(), original)
        self.output.write_bytes(nonce + ciphertext + bytes(16))
        with patch("cryptocore.aead.file_io.tempfile.NamedTemporaryFile") as output_factory:
            with self.assertRaises(AuthenticationError): transform_gcm_file(self.output, self.restored, KEY, False, None)
            output_factory.assert_not_called()
        self.assertEqual(self.restored.read_bytes(), original)
        self.assert_clean()

    def test_filesystem_errors_cleanup_and_input_aliases(self):
        nonce = bytes(range(12))
        self.output.write_bytes(b"KEEP")
        for source in (self.root / "missing", self.root):
            with self.assertRaises(OSError): transform_gcm_file(source, self.output, KEY, True, nonce)
            self.assertEqual(self.output.read_bytes(), b"KEEP")
        for target in (self.source, self.root / "absent" / "file"):
            with self.assertRaises((ValueError, OSError)): transform_gcm_file(self.source, target, KEY, True, nonce)
        alias = self.root / "hardlink"
        os.link(self.source, alias)
        with self.assertRaises(ValueError): transform_gcm_file(self.source, alias, KEY, True, nonce)
        ciphertext, tag = encrypt(KEY, nonce, self.source.read_bytes())
        self.restored.write_bytes(nonce + ciphertext + tag)
        for encrypting, source in ((True, self.source), (False, self.restored)):
            for name in ("fsync", "replace"):
                with patch(f"cryptocore.aead.file_io.os.{name}", side_effect=OSError("injected IO failure")):
                    with self.assertRaises(OSError): transform_gcm_file(source, self.output, KEY, encrypting, nonce if encrypting else None)
                self.assertEqual(self.output.read_bytes(), b"KEEP")
                self.assert_clean()
        for chunk_size in (0, -1, 65537, True):
            with self.assertRaises(ValueError): transform_gcm_file(self.source, self.output, KEY, True, nonce, chunk_size=chunk_size)

    def test_snapshot_write_read_failures_and_cleanup(self):
        nonce = bytes(12)
        with GCMDecryptor(KEY, nonce) as ctx:
            snapshot = ctx._snapshot
            with patch.object(ctx, "_snapshot") as failing:
                failing.write.side_effect = OSError("snapshot full")
                with self.assertRaises(OSError): ctx.update(b"ciphertext")
                failing.close.assert_called_once()
            snapshot.close()
        self.assert_clean()

    def test_partial_reads_writes_and_output_failure_cleanup(self):
        nonce = bytes(12)
        original = self.source.read_bytes()
        self.output.write_bytes(b"KEEP")
        for encrypting in (False, True):
            with patch("cryptocore.aead.file_io.Path.open") as opener:
                stream = opener.return_value.__enter__.return_value
                stream.read.side_effect = [nonce, b"x" * 30, OSError("partial read failure")] if not encrypting else [b"x" * 30, OSError("partial read failure")]
                with self.assertRaises(OSError): transform_gcm_file(self.source, self.output, KEY, encrypting, nonce if encrypting else None)
            self.assertEqual(self.source.read_bytes(), original)
            self.assertEqual(self.output.read_bytes(), b"KEEP")
            self.assert_clean()
        real_temporary = tempfile.NamedTemporaryFile
        for partial in (False, True):
            def failing_output(*args, **kwargs):
                stream = real_temporary(*args, **kwargs)
                if partial:
                    stream.write = lambda data: max(0, len(data) - 1)
                else:
                    def fail(data): raise OSError("partial write failure")
                    stream.write = fail
                return stream
            with patch("cryptocore.aead.file_io.tempfile.NamedTemporaryFile", side_effect=failing_output):
                with self.assertRaises(OSError): transform_gcm_file(self.source, self.output, KEY, True, nonce)
            self.assertEqual(self.output.read_bytes(), b"KEEP")
            self.assert_clean()
        ciphertext, tag = encrypt(KEY, nonce, b"secret")
        with GCMDecryptor(KEY, nonce) as ctx:
            snapshot = ctx._snapshot
            with patch.object(ctx, "_snapshot") as failing:
                failing.write.return_value = 0
                with self.assertRaises(OSError): ctx.update(ciphertext)
                failing.close.assert_called_once()
            snapshot.close()
        with GCMDecryptor(KEY, nonce) as ctx:
            ctx.update(ciphertext); ctx.finalize(tag)
            snapshot = ctx._snapshot
            with patch.object(ctx, "_snapshot") as failing:
                failing.read.side_effect = OSError("snapshot read failure")
                with self.assertRaises(OSError): ctx.read()
                failing.close.assert_called_once()
            snapshot.close()
