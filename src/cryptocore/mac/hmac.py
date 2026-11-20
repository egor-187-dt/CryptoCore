"""Incremental HMAC-SHA256 (RFC 2104 section 2), using CryptoCore SHA256.

Only tag comparison is delegated to the standard library. Digest snapshots
leave the message state intact; no complete message or raw key is retained.
"""
from hmac import compare_digest

from ..hash.sha256 import SHA256


class HMAC:
    """Authenticate bytes with a variable-length bytes key, including b''.

    A digest is always the full 32-byte SHA-256 tag. The empty key is supported
    mathematically, but applications should use an unpredictable secret key.
    Python objects and arithmetic do not provide guaranteed secret erasure or
    constant-time execution; compare_digest protects the final tag comparison.
    """

    __slots__ = ("_inner", "_outer")
    block_size = 64
    digest_size = 32
    name = "hmac-sha256"

    def __init__(self, key: bytes):
        if not isinstance(key, bytes):
            raise TypeError("key must be bytes")
        if len(key) > self.block_size:
            context = SHA256()
            context.update(key)
            key = context.digest()
        key = key.ljust(self.block_size, b"\x00")
        self._inner = SHA256()
        self._outer = SHA256()
        self._inner.update(bytes(value ^ 0x36 for value in key))
        self._outer.update(bytes(value ^ 0x5c for value in key))

    def update(self, data: bytes) -> None:
        """Consume bytes while retaining only the hash state and block tail."""
        self._inner.update(data)

    def copy(self):
        """Return an independent snapshot of the message and keyed states."""
        other = object.__new__(type(self))
        other._inner = self._inner.copy()
        other._outer = self._outer.copy()
        return other

    def digest(self) -> bytes:
        """Return the full tag without changing this context."""
        outer = self._outer.copy()
        outer.update(self._inner.digest())
        return outer.digest()

    def hexdigest(self) -> str:
        """Return exactly 64 lowercase hexadecimal characters."""
        return self.digest().hex()

    def verify(self, expected: bytes) -> bool:
        """Compare a full binary tag using the constant-time library helper."""
        if not isinstance(expected, bytes):
            raise TypeError("expected tag must be bytes")
        return compare_digest(self.digest(), expected)
