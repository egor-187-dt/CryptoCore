"""Final cross-component scenarios and real fault-injected filesystem writes."""
import hashlib
import hmac
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad as reference_pad
from cryptocore import file_io
from cryptocore.kdf import derive_key
from cryptocore.modes import create_context
from tests.support import KEY, METRICS, run_cli


class FinalIOTests(unittest.TestCase):
    def test_invalid_parser_arguments_do_not_echo_secret_key_values(self):
        public_key = "3a" * 16
        aes = ["--algorithm", "aes", "--mode", "ecb", "--key", public_key, "--input", "unused", "--output", "unused-out"]
        cases = [aes + ["--encrypt", "--unknown", public_key], aes + ["--encrypt=" + public_key],
                 ["dgst", "--hmac", "--key", public_key, "--input", "unused", "--unknown", public_key],
                 ["dgst", "--hmac", "--key", public_key, "--input", "unused", "--algorithm", public_key]]
        for args in cases:
            with self.subTest(command=args[:2]):
                result = run_cli(*args)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertNotIn(public_key.encode(), result.stderr)

    def test_short_header_body_and_final_writes_preserve_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); source = root / "plain.bin"; target = root / "cipher.bin"
            source.write_bytes(bytes(range(32)))
            factory = file_io.tempfile.NamedTemporaryFile
            for fail_at in (1, 2, 3):
                with self.subTest(write_call=fail_at):
                    target.write_bytes(b"KEEP ORIGINAL")
                    class ShortWriter:
                        def __init__(self, *args, **kwargs):
                            self.stream = factory(*args, **kwargs); self.calls = 0
                        def __enter__(self): self.stream.__enter__(); return self
                        def __exit__(self, *args): return self.stream.__exit__(*args)
                        def __getattr__(self, name): return getattr(self.stream, name)
                        def write(self, data):
                            self.calls += 1
                            return self.stream.write(data[:-1] if self.calls == fail_at else data)
                    with patch.object(file_io.tempfile, "NamedTemporaryFile", ShortWriter):
                        with self.assertRaises(OSError):
                            file_io.transform_file(source, target, lambda _: create_context("ecb", KEY, True), output_prefix=bytes(16))
                    self.assertEqual(target.read_bytes(), b"KEEP ORIGINAL")
                    self.assertEqual(source.read_bytes(), bytes(range(32)))
                    self.assertEqual(set(root.iterdir()), {source, target})

    def test_file_metadata_is_validated_before_source_open(self):
        for options in ({"chunk_size": 0}, {"chunk_size": True}, {"header_size": -1}, {"header_size": True}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                file_io.transform_file("missing-input", "unused-output", lambda _: None, **options)


class FinalIntegrationTests(unittest.TestCase):
    def test_password_hierarchy_all_modes_hashes_hmac_and_tamper(self):
        password = "public final integration fixture"; salt = bytes(range(16))
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); master_file = root / "master.key"
            result = run_cli("derive", "--password", password, "--salt", salt.hex(), "--iterations", "2", "--length", "32", "--output", str(master_file))
            self.assertEqual(result.returncode, 0, result.stderr)
            master = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 2, 32)
            self.assertEqual(master_file.read_bytes(), master)
            self.assertEqual(result.stdout, f"{master.hex()}  {salt.hex()}\n".encode())
            ke, km = derive_key(master, "encryption", 16), derive_key(master, "authentication", 32)
            self.assertEqual(ke, hmac.digest(master, b"encryption\0\0\0\1", "sha256")[:16])
            self.assertEqual(km, hmac.digest(master, b"authentication\0\0\0\1", "sha256"))
            plaintext = bytes(range(256)) * 32 + b"\0"; source = root / "message.bin"; source.write_bytes(plaintext)
            aad = b"final\x00context\xff"; cases = []
            for mode in ("ecb", "cbc", "cfb", "ofb", "ctr", "gcm"):
                encrypted, restored = root / (mode + ".enc"), root / (mode + ".out")
                base = ["--algorithm", "aes", "--mode", mode, "--key", ke.hex()]
                if mode == "gcm": base += ["--aad", aad.hex()]
                enc = run_cli(*base, "--encrypt", "--input", str(source), "--output", str(encrypted))
                self.assertEqual(enc.returncode, 0, enc.stderr)
                frame = encrypted.read_bytes()
                if mode == "gcm":
                    oracle = AES.new(ke, AES.MODE_GCM, nonce=frame[:12]); oracle.update(aad)
                    self.assertEqual(oracle.decrypt_and_verify(frame[12:-16], frame[-16:]), plaintext)
                else:
                    if mode == "ecb": oracle = AES.new(ke, AES.MODE_ECB); expected = oracle.encrypt(reference_pad(plaintext, 16)); actual = frame
                    else:
                        options = {"iv": frame[:16]}
                        if mode == "cfb": options["segment_size"] = 128
                        if mode == "ctr": options = {"nonce": b"", "initial_value": int.from_bytes(frame[:16], "big")}
                        oracle = AES.new(ke, {"cbc": AES.MODE_CBC, "cfb": AES.MODE_CFB, "ofb": AES.MODE_OFB, "ctr": AES.MODE_CTR}[mode], **options)
                        expected = oracle.encrypt(reference_pad(plaintext, 16) if mode == "cbc" else plaintext); actual = frame[16:]
                    self.assertEqual(actual, expected)
                dec = run_cli(*base, "--decrypt", "--input", str(encrypted), "--output", str(restored))
                self.assertEqual(dec.returncode, 0, dec.stderr); self.assertEqual(restored.read_bytes(), plaintext)
                cases.append(mode)
            for algorithm, oracle in (("sha256", hashlib.sha256), ("sha3-256", hashlib.sha3_256)):
                digest = run_cli("dgst", "--algorithm", algorithm, "--input", str(source))
                self.assertEqual(digest.returncode, 0, digest.stderr)
                self.assertEqual(digest.stdout, f"{oracle(plaintext).hexdigest()}  {source}\n".encode())
            record = root / "message.mac"
            base = ["dgst", "--hmac", "--key", km.hex(), "--input", str(source)]
            generated = run_cli(*base, "--output", str(record))
            self.assertEqual(generated.returncode, 0, generated.stderr)
            self.assertEqual(record.read_bytes(), f"{hmac.digest(km, plaintext, 'sha256').hex()} {source}\n".encode())
            verified = run_cli(*base, "--verify", str(record)); self.assertEqual(verified.returncode, 0, verified.stderr)
            source.write_bytes(bytes([plaintext[0] ^ 1]) + plaintext[1:])
            refused = run_cli(*base, "--verify", str(record)); self.assertEqual(refused.returncode, 1); self.assertEqual(refused.stdout, b"")
            gcm = root / "gcm.enc"; frame = bytearray(gcm.read_bytes()); frame[-1] ^= 1; gcm.write_bytes(frame)
            untouched = root / "gcm.out"; untouched.write_bytes(b"KEEP ORIGINAL")
            failure = run_cli("--algorithm", "aes", "--mode", "gcm", "--key", ke.hex(), "--aad", aad.hex(), "--decrypt", "--input", str(gcm), "--output", str(untouched))
            self.assertEqual(failure.returncode, 1); self.assertEqual(failure.stdout, b""); self.assertEqual(untouched.read_bytes(), b"KEEP ORIGINAL")
            METRICS["s8_cross_component_pipeline"] = {"modes": cases, "independent_mode_oracles": True, "password_to_separate_keys": True, "hashes": 2, "hmac_verified_and_tamper_rejected": True, "gcm_tamper_preserved_output": True}

    def test_derived_keys_with_etm_and_wrong_authentication_context(self):
        from cryptocore.aead import AuthenticationError
        from cryptocore.aead.encrypt_then_mac import EncryptThenMAC
        master = hashlib.pbkdf2_hmac("sha256", b"public master example", bytes(range(16)), 2, 32)
        ke = derive_key(master, "encryption", 16); km = derive_key(master, "authentication", 32)
        context = EncryptThenMAC(ke, km)
        frame = context.encrypt(b"public\0data", bytes(16), b"metadata")
        self.assertEqual(context.decrypt(frame, bytes(16), b"metadata"), b"public\0data")
        wrong = EncryptThenMAC(ke, derive_key(master, "wrong-authentication-purpose", 32))
        with self.assertRaises(AuthenticationError): wrong.decrypt(frame, bytes(16), b"metadata")
        with self.assertRaises(AuthenticationError): context.decrypt(frame, bytes(16), b"changed metadata")
