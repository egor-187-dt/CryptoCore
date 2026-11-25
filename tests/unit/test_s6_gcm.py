"""Official CAVP KAT, independent references, boundaries and fail-closed states."""
import json
import random
import unittest
from unittest.mock import patch

from Crypto.Cipher import AES
from cryptocore.aead import AuthenticationError
from cryptocore.modes import gcm
from tests.openssl_evp import EVP
from tests.support import ROOT, METRICS, KEY


class GCMTests(unittest.TestCase):
    def test_official_nist_full_tag_vectors(self):
        fixture = json.loads((ROOT / "tests/vectors/nist_gcm.json").read_text())
        counts = {"encrypt": 0, "decrypt_success": 0, "decrypt_reject": 0}
        lengths = {"nonce": set(), "plaintext": set(), "aad": set()}
        self.assertEqual(len(fixture["cases"]), 2250)
        for case in fixture["cases"]:
            values = {k: bytes.fromhex(case[k]) for k in ("Key", "IV", "AAD", "CT", "Tag")}
            p = case["parameters"]
            for field, column in (("Key", "Keylen"), ("IV", "IVlen"), ("AAD", "AADlen"), ("CT", "PTlen"), ("Tag", "Taglen")):
                self.assertEqual(len(values[field]) * 8, p[column], (case["source"], case["Count"], field))
            key, nonce, aad, ciphertext, tag = (values[k] for k in ("Key", "IV", "AAD", "CT", "Tag"))
            lengths["nonce"].add(len(nonce)); lengths["plaintext"].add(len(ciphertext)); lengths["aad"].add(len(aad))
            with self.subTest(source=case["source"], count=case["Count"], parameters=p):
                if "Encrypt" in case["source"]:
                    self.assertEqual(gcm.encrypt(key, nonce, bytes.fromhex(case["PT"]), aad), (ciphertext, tag))
                    counts["encrypt"] += 1
                elif case.get("FAIL"):
                    with self.assertRaises(AuthenticationError):
                        gcm.decrypt(key, nonce, ciphertext, tag, aad)
                    counts["decrypt_reject"] += 1
                else:
                    self.assertEqual(gcm.decrypt(key, nonce, ciphertext, tag, aad), bytes.fromhex(case["PT"]))
                    counts["decrypt_success"] += 1
        METRICS["gcm_nist_cavp"] = {**counts, "lengths_bytes": {k: sorted(v) for k, v in lengths.items()},
                                   "scope": fixture["scope"], "archive_sha256": fixture["archive_sha256"]}

    def test_field_tables_and_inc32(self):
        rng = random.Random(638)
        for _ in range(256):
            x, y = rng.getrandbits(128), rng.getrandbits(128)
            self.assertEqual(gcm._Multiplier(y)(x), gcm.gf_multiply(x, y))
            self.assertEqual(gcm.gf_multiply(x, 1 << 127), x)
            self.assertEqual(gcm.gf_multiply(x, 0), 0)
        prefix = bytes(range(12))
        self.assertEqual(gcm.inc32(prefix + b"\xff" * 4), prefix + bytes(4))
        self.assertEqual(gcm.inc32(prefix + bytes(4)), prefix + b"\0\0\0\1")
        for invalid in (b"", bytes(15), bytes(17), "x"):
            with self.assertRaises((ValueError, TypeError)):
                gcm.inc32(invalid)
        auth = gcm.GCMAuthenticator(KEY, bytes(12))
        ctr = gcm._GCTR(auth._aes, prefix + b"\xff\xff\xff\xfe")
        result = ctr.update(bytes(32))
        self.assertEqual(result, auth._aes.encrypt_block(prefix + b"\xff" * 4) + auth._aes.encrypt_block(prefix + bytes(4)))
        ctr.blocks = gcm.MAX_BLOCKS
        with self.assertRaises(ValueError):
            ctr.update(b"x")

    def test_stream_partitions_against_independent_implementations(self):
        rng = random.Random(0x600D)
        evp, count = EVP(), 0
        for nonce_length in (1, 8, 12, 13, 16, 128):
            for length in (0, 1, 15, 16, 17, 31, 32, 33, 127, 1025):
                nonce, plaintext, aad = rng.randbytes(nonce_length), rng.randbytes(length), rng.randbytes((length * 3) % 137)
                oracle = AES.new(KEY, AES.MODE_GCM, nonce=nonce, mac_len=16)
                oracle.update(aad)
                expected = oracle.encrypt_and_digest(plaintext)
                self.assertEqual(evp.encrypt(KEY, nonce, plaintext, aad), expected)
                context = gcm.GCMEncryptor(KEY, nonce)
                for i in range(0, len(aad), 7): context.update_aad(aad[i:i+7])
                parts, offset = [], 0
                while offset < len(plaintext):
                    take = rng.randrange(1, 35)
                    parts.append(context.update(plaintext[offset:offset+take])); offset += take
                ciphertext, tag = b"".join(parts), context.finalize()
                self.assertEqual((ciphertext, tag), expected)
                self.assertEqual(evp.decrypt(KEY, nonce, ciphertext, tag, aad), plaintext)
                with gcm.GCMDecryptor(KEY, nonce) as decoder:
                    for i in range(0, len(aad), 3): decoder.update_aad(aad[i:i+3])
                    for i in range(0, len(ciphertext), 11): self.assertIsNone(decoder.update(ciphertext[i:i+11]))
                    decoder.finalize(tag)
                    decoded = []
                    while chunk := decoder.read(13): decoded.append(chunk)
                    self.assertEqual(b"".join(decoded), plaintext)
                count += 1
        METRICS["gcm_independent_partition_cases"] = count
        METRICS["openssl_evp"] = {**evp.provenance(), "both_directions": count}

    def test_every_bit_tampering_and_wrong_key(self):
        nonce, plaintext, aad = bytes(range(12)), bytes(range(33)), bytes(range(17))
        ciphertext, tag = gcm.encrypt(KEY, nonce, plaintext, aad)
        attempts = 0
        for which, data in enumerate((nonce, ciphertext, tag, aad, KEY)):
            for bit in range(len(data) * 8):
                changed = bytearray(data); changed[bit // 8] ^= 1 << (bit % 8)
                values = [nonce, ciphertext, tag, aad, KEY]; values[which] = bytes(changed)
                n, c, t, a, k = values
                with self.assertRaises(AuthenticationError): gcm.decrypt(k, n, c, t, a)
                attempts += 1
        for cut in range(16):
            with self.assertRaises(AuthenticationError): gcm.decrypt(KEY, nonce, ciphertext, tag[:cut], aad)
        with patch.object(gcm, "compare_digest", return_value=False) as compare:
            with self.assertRaises(AuthenticationError): gcm.decrypt(KEY, nonce, ciphertext, tag, aad)
            compare.assert_called_once_with(tag, tag)
        METRICS["gcm_bit_tamper_rejections"] = attempts

    def test_lengths_types_and_terminal_states(self):
        for nonce in (b"", "bad", None):
            with self.assertRaises((ValueError, TypeError)): gcm.GCMEncryptor(KEY, nonce)
        for key in (b"", bytes(24), bytes(32), "bad"):
            with self.assertRaises(ValueError): gcm.GCMEncryptor(key, bytes(12))
        for field, limit, method in (("_aad_bytes", gcm.MAX_AAD_BYTES, "update_aad"),
                                      ("_data_bytes", gcm.MAX_DATA_BYTES, "update_ciphertext")):
            ctx = gcm.GCMAuthenticator(KEY, bytes(12)); setattr(ctx, field, limit)
            with self.assertRaises(ValueError): getattr(ctx, method)(b"x")
            with self.assertRaises(ValueError): ctx.finalize()
        ctx = gcm.GCMEncryptor(KEY, bytes(12)); ctx.update(b"x")
        with self.assertRaises(ValueError): ctx.update_aad(b"")
        with self.assertRaises(ValueError): ctx.finalize()
        ctx = gcm.GCMEncryptor(KEY, bytes(12)); ctx.finalize()
        for operation in (lambda: ctx.finalize(), lambda: ctx.update(b""), lambda: ctx.update_aad(b"")):
            with self.assertRaises(ValueError): operation()
        ctx = gcm.GCMEncryptor(KEY, bytes(12))
        with self.assertRaises(TypeError): ctx.update(bytearray(b"abc"))
        with self.assertRaises(ValueError): ctx.update(b"valid")

    def test_no_plaintext_before_verify_and_cleanup(self):
        ciphertext, tag = gcm.encrypt(KEY, bytes(12), b"secret")
        ctx = gcm.GCMDecryptor(KEY, bytes(12)); ctx.update(ciphertext)
        with self.assertRaises(ValueError): ctx.read()
        self.assertTrue(ctx._snapshot.closed)

        with self.assertRaises(ValueError): ctx.finalize(tag)
        ctx = gcm.GCMDecryptor(KEY, bytes(12)); ctx.update(ciphertext)
        with self.assertRaises(AuthenticationError): ctx.finalize(bytes(16))
        self.assertTrue(ctx._snapshot.closed)
        with self.assertRaises(ValueError): ctx.read()
        ctx = gcm.GCMDecryptor(KEY, bytes(12)); ctx.update(ciphertext); ctx.finalize(tag)
        with self.assertRaises(ValueError): ctx.read(-1)
        self.assertTrue(ctx._snapshot.closed)

    def test_nonce_reuse_hazard_and_no_context_reuse(self):
        nonce = bytes(12)
        first, _ = gcm.encrypt(KEY, nonce, b"A" * 32)
        second, _ = gcm.encrypt(KEY, nonce, b"B" * 32)
        self.assertEqual(bytes(a ^ b for a, b in zip(first, second)), bytes([ord("A") ^ ord("B")]) * 32)
        context = gcm.GCMEncryptor(KEY, nonce)
        context.update(b"a"); context.finalize()
        with self.assertRaises(ValueError): context.update(b"b")
        METRICS["gcm_nonce_reuse_analysis"] = "Repeated nonce reveals XOR of plaintexts; explicit API caller must ensure uniqueness; no global ledger claimed"
