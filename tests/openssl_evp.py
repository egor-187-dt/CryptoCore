"""Independent test-only OpenSSL EVP adapter, never imported by runtime code.

    EVP_EncryptInit_ex / Update / Final_ex + AEAD controls, OpenSSL 3.x.
    ctypes uses the C calling convention and explicit ABI signatures.
"""
import ctypes as C
import hashlib
import os
from pathlib import Path


class EVP:
    def __init__(self):
        configured = os.environ.get("CRYPTOCORE_LIBCRYPTO")
        self.path = Path(configured or "C:/Program Files/Git/mingw64/bin/libcrypto-3-x64.dll").resolve()
        self._dll_directory = os.add_dll_directory(str(self.path.parent)) if os.name == "nt" else None
        self.lib = C.CDLL(str(self.path))
        signatures = {
            "OpenSSL_version": (C.c_char_p, [C.c_int]),
            "EVP_CIPHER_CTX_new": (C.c_void_p, []),
            "EVP_CIPHER_CTX_free": (None, [C.c_void_p]),
            "EVP_aes_128_gcm": (C.c_void_p, []),
            "EVP_CIPHER_CTX_ctrl": (C.c_int, [C.c_void_p, C.c_int, C.c_int, C.c_void_p]),
        }
        for prefix in ("Encrypt", "Decrypt"):
            signatures[f"EVP_{prefix}Init_ex"] = (C.c_int, [C.c_void_p] * 5)
            signatures[f"EVP_{prefix}Update"] = (C.c_int, [C.c_void_p, C.c_void_p, C.POINTER(C.c_int), C.c_void_p, C.c_int])
            signatures[f"EVP_{prefix}Final_ex"] = (C.c_int, [C.c_void_p, C.c_void_p, C.POINTER(C.c_int)])
        for name, (result, arguments) in signatures.items():
            function = getattr(self.lib, name)
            function.restype, function.argtypes = result, arguments

    def provenance(self):
        return {"library": str(self.path), "sha256": hashlib.sha256(self.path.read_bytes()).hexdigest(),
                "version": self.lib.OpenSSL_version(0).decode("ascii"),
                "interface": "EVP AES-128-GCM; ctypes C ABI; no openssl enc fallback"}

    def context(self, key, nonce, encrypt=True):
        return EVPContext(self, key, nonce, encrypt)

    def encrypt(self, key, nonce, data, aad=b""):
        with self.context(key, nonce) as ctx:
            ctx.aad(aad)
            return ctx.update(data), ctx.finish()

    def decrypt(self, key, nonce, data, tag, aad=b""):
        with self.context(key, nonce, False) as ctx:
            ctx.aad(aad)
            plaintext = ctx.update(data)
            ctx.finish(tag)
            return plaintext


class EVPContext:
    def __init__(self, owner, key, nonce, encrypt):
        self.owner, self.lib, self.encrypting = owner, owner.lib, encrypt
        self.ctx = self.lib.EVP_CIPHER_CTX_new()
        if not self.ctx:
            raise RuntimeError("EVP context allocation failed")
        prefix = "Encrypt" if encrypt else "Decrypt"
        self.init = getattr(self.lib, f"EVP_{prefix}Init_ex")
        self.feed = getattr(self.lib, f"EVP_{prefix}Update")
        self.final = getattr(self.lib, f"EVP_{prefix}Final_ex")
        try:
            self.check(self.init(self.ctx, self.lib.EVP_aes_128_gcm(), None, None, None))
            self.check(self.lib.EVP_CIPHER_CTX_ctrl(self.ctx, 0x9, len(nonce), None))
            self.check(self.init(self.ctx, None, None, C.c_char_p(key), C.c_char_p(nonce)))
        except BaseException:
            self.close()
            raise

    @staticmethod
    def check(value):
        if value != 1:
            raise ValueError("OpenSSL EVP operation/authentication failed")

    def aad(self, data):
        if len(data) > 0x7FFFFFFF:
            raise ValueError("Chunk exceeds EVP int range")
        length = C.c_int()
        self.check(self.feed(self.ctx, None, C.byref(length), C.c_char_p(data), len(data)))

    def update(self, data):
        if len(data) > 0x7FFFFFFF:
            raise ValueError("Chunk exceeds EVP int range")
        output, length = C.create_string_buffer(len(data) + 16), C.c_int()
        self.check(self.feed(self.ctx, output, C.byref(length), C.c_char_p(data), len(data)))
        return output.raw[:length.value]

    def finish(self, tag=None):
        output, length = C.create_string_buffer(16), C.c_int()
        if not self.encrypting:
            if not isinstance(tag, bytes) or len(tag) != 16:
                raise ValueError("Expected full GCM tag")
            self.check(self.lib.EVP_CIPHER_CTX_ctrl(self.ctx, 0x11, 16, C.c_char_p(tag)))
        self.check(self.final(self.ctx, output, C.byref(length)))
        if self.encrypting:
            self.check(self.lib.EVP_CIPHER_CTX_ctrl(self.ctx, 0x10, 16, output))
            return output.raw[:16]

    def close(self):
        if self.ctx:
            self.lib.EVP_CIPHER_CTX_free(self.ctx)
            self.ctx = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
