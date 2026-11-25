"""Own byte-oriented AES-128-GCM, SP 800-38D sections 5.2, 6 and 7.

Only AES single-block encryption and compare_digest are library primitives.
Contexts are single-use. Nonces are explicit: callers must ensure uniqueness
per key and enforce the global invocation budget (section 8). No global nonce
ledger, constant-time Python arithmetic, or guaranteed key erasure is claimed.
"""
from hmac import compare_digest
import tempfile

from ..aes import AES128
from ..aead import AuthenticationError

MAX_AAD_BYTES = ((1 << 64) - 1) // 8
MAX_NONCE_BYTES = MAX_AAD_BYTES
MAX_DATA_BYTES = (1 << 36) - 32
MAX_BLOCKS = (1 << 32) - 2
_R = 0xE1000000000000000000000000000000


def _bytes(data):
    if not isinstance(data, bytes):
        raise TypeError("Expected bytes")


def inc32(block: bytes) -> bytes:
    """Increment only the rightmost 32 bits, modulo 2**32 (section 6.2)."""
    _bytes(block)
    if len(block) != 16:
        raise ValueError("Counter block must contain 16 bytes")
    return block[:12] + ((int.from_bytes(block[12:]) + 1) & 0xFFFFFFFF).to_bytes(4)


def gf_multiply(x: int, y: int) -> int:
    """Algorithm 1; used to independently check the table-based multiplier."""
    if type(x) is not int or type(y) is not int or not (0 <= x < 1 << 128 and 0 <= y < 1 << 128):
        raise ValueError("Field elements must be unsigned 128-bit integers")
    z, v = 0, y
    for bit in range(127, -1, -1):
        if (x >> bit) & 1:
            z ^= v
        v = (v >> 1) ^ (_R if v & 1 else 0)
    return z


class _Multiplier:
    """16 position tables of 256 entries, computed by field linearity.

    Bounded per-key memory; lookups depend on data and are NOT constant-time.
    """

    def __init__(self, h):
        tables, v = [], h
        for _ in range(16):
            basis = []
            for _ in range(8):
                basis.append(v)
                v = (v >> 1) ^ (_R if v & 1 else 0)
            table = [0] * 256
            for bit, value in enumerate(reversed(basis)):
                for prefix in range(1 << bit):
                    table[(1 << bit) | prefix] = table[prefix] ^ value
            tables.append(table)
        self.tables = tables

    def __call__(self, value):
        result = 0
        for table, byte in zip(self.tables, value.to_bytes(16)):
            result ^= table[byte]
        return result


class _GHASH:
    def __init__(self, multiply):
        self.multiply, self.value, self.tail = multiply, 0, b""

    def update(self, data):
        view = memoryview(data)
        if self.tail:
            take = min(16 - len(self.tail), len(view))
            self.tail += view[:take].tobytes()
            view = view[take:]
            if len(self.tail) == 16:
                self.value = self.multiply(self.value ^ int.from_bytes(self.tail))
                self.tail = b""
        end = len(view) // 16 * 16
        value, multiply = self.value, self.multiply
        for offset in range(0, end, 16):
            value = multiply(value ^ int.from_bytes(view[offset:offset + 16]))
        self.value, self.tail = value, view[end:].tobytes() if end < len(view) else self.tail

    def pad(self):
        if self.tail:
            self.value = self.multiply(self.value ^ int.from_bytes(self.tail.ljust(16, b"\0")))
            self.tail = b""


class GCMAuthenticator:
    """Incremental AAD then ciphertext authentication; retains at most 15 bytes."""

    def __init__(self, key: bytes, nonce: bytes):
        _bytes(nonce)
        if not 1 <= len(nonce) <= MAX_NONCE_BYTES:
            raise ValueError("Nonce length outside SP 800-38D byte limits")
        self._aes = AES128(key)
        multiply = _Multiplier(int.from_bytes(self._aes.encrypt_block(bytes(16))))
        if len(nonce) == 12:
            self._j0 = nonce + b"\0\0\0\1"
        else:
            iv_hash = _GHASH(multiply)
            iv_hash.update(nonce)
            iv_hash.pad()
            iv_hash.update(bytes(8) + (len(nonce) * 8).to_bytes(8))
            self._j0 = iv_hash.value.to_bytes(16)
        self._hash = _GHASH(multiply)
        self._aad_bytes = self._data_bytes = 0
        self._phase = "aad"

    def _active(self):
        if self._phase not in ("aad", "data"):
            raise ValueError("GCM context is finalized or failed")

    def update_aad(self, data: bytes) -> None:
        try:
            self._active()
            _bytes(data)
            if self._phase != "aad":
                raise ValueError("AAD must precede ciphertext")
            if self._aad_bytes + len(data) > MAX_AAD_BYTES:
                raise ValueError("AAD length exceeds SP 800-38D limit")
            self._hash.update(data)
            self._aad_bytes += len(data)
        except BaseException:
            self._phase = "failed"
            raise

    def update_ciphertext(self, data: bytes) -> None:
        try:
            self._active()
            _bytes(data)
            if self._data_bytes + len(data) > MAX_DATA_BYTES:
                raise ValueError("Message length exceeds SP 800-38D limit")
            if self._phase == "aad":
                self._hash.pad()
                self._phase = "data"
            self._hash.update(data)
            self._data_bytes += len(data)
        except BaseException:
            self._phase = "failed"
            raise

    def finalize(self) -> bytes:
        try:
            self._active()
            self._hash.pad()
            self._hash.update((self._aad_bytes * 8).to_bytes(8) + (self._data_bytes * 8).to_bytes(8))
            mask = int.from_bytes(self._aes.encrypt_block(self._j0))
            return (self._hash.value ^ mask).to_bytes(16)
        finally:
            self._phase = "finalized"

    def verify(self, tag: bytes) -> None:
        expected = self.finalize()
        if not isinstance(tag, bytes) or len(tag) != 16 or not compare_digest(expected, tag):
            self._phase = "failed"
            raise AuthenticationError()


class _GCTR:
    def __init__(self, aes, j0):
        self.aes, self.counter = aes, j0
        self.blocks, self.tail = 0, b""

    def update(self, data):
        _bytes(data)
        needed = (max(0, len(data) - len(self.tail)) + 15) // 16
        if self.blocks + needed > MAX_BLOCKS:
            raise ValueError("GCM counter block budget exhausted")
        result = bytearray(len(data))
        offset = 0
        while offset < len(data):
            if not self.tail:
                self.counter = inc32(self.counter)
                self.tail = self.aes.encrypt_block(self.counter)
                self.blocks += 1
            take = min(len(self.tail), len(data) - offset)
            for index in range(take):
                result[offset + index] = data[offset + index] ^ self.tail[index]
            offset += take
            self.tail = self.tail[take:]
        return bytes(result)


class GCMEncryptor:
    """Single-use encryption. finalize() returns the separate 16-byte tag."""

    def __init__(self, key: bytes, nonce: bytes):
        self._auth = GCMAuthenticator(key, nonce)
        self._gctr = _GCTR(self._auth._aes, self._auth._j0)

    def update_aad(self, data: bytes) -> None:
        self._auth.update_aad(data)

    def update(self, data: bytes) -> bytes:
        try:
            self._auth._active()
            _bytes(data)
            if self._auth._data_bytes + len(data) > MAX_DATA_BYTES:
                raise ValueError("Message length exceeds SP 800-38D limit")
            ciphertext = self._gctr.update(data)
            self._auth.update_ciphertext(ciphertext)
            return ciphertext
        except BaseException:
            self._auth._phase = "failed"
            raise

    def finalize(self) -> bytes:
        return self._auth.finalize()


class GCMDecryptor:
    """Authenticate a private ciphertext snapshot before any plaintext exists.

    update() returns None. finalize(tag) verifies; only then may read(size)
    return plaintext in bounded chunks. Always use a with statement or close().
    """

    def __init__(self, key: bytes, nonce: bytes):
        self._auth = GCMAuthenticator(key, nonce)
        self._gctr = _GCTR(self._auth._aes, self._auth._j0)
        self._snapshot = tempfile.TemporaryFile(mode="w+b")
        self._state = "input"

    def _input(self):
        if self._state != "input":
            raise ValueError("GCM decryptor is not accepting input")

    def update_aad(self, data: bytes) -> None:
        try:
            self._input()
            self._auth.update_aad(data)
        except BaseException:
            self.close()
            raise

    def update(self, data: bytes) -> None:
        try:
            self._input()
            self._auth.update_ciphertext(data)
            if self._snapshot.write(data) != len(data):
                raise OSError("Incomplete ciphertext snapshot write")
        except BaseException:
            self.close()
            raise

    def finalize(self, tag: bytes) -> None:
        try:
            self._input()
            self._auth.verify(tag)
            self._snapshot.seek(0)
            self._state = "verified"
        except BaseException:
            self.close()
            raise

    def read(self, size: int = 65536) -> bytes:
        try:
            if self._state != "verified":
                raise ValueError("Plaintext is unavailable before successful authentication")
            if type(size) is not int or not 1 <= size <= 65536:
                raise ValueError("Read size must be between 1 and 65536 bytes")
            data = self._snapshot.read(size)
            if not data:
                self.close()
                return b""
            return self._gctr.update(data)
        except BaseException:
            self.close()
            raise

    def close(self) -> None:
        self._state = "closed"
        self._snapshot.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def encrypt(key: bytes, nonce: bytes, plaintext: bytes, aad: bytes = b"") -> tuple[bytes, bytes]:
    """Small in-memory convenience API; explicit nonce is never generated here."""
    context = GCMEncryptor(key, nonce)
    context.update_aad(aad)
    return context.update(plaintext), context.finalize()


def decrypt(key: bytes, nonce: bytes, ciphertext: bytes, tag: bytes, aad: bytes = b"") -> bytes:
    """Small in-memory API; large files should consume GCMDecryptor.read()."""
    with GCMDecryptor(key, nonce) as context:
        context.update_aad(aad)
        context.update(ciphertext)
        context.finalize(tag)
        result = []
        while chunk := context.read():
            result.append(chunk)
        return b"".join(result)
