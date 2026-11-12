"""SHA-256 from FIPS 180-4, sections 4.1.2, 4.2.2, 5 and 6.2.

The only retained input is an incomplete 64-byte block. digest() finalizes a
copy, so callers may read a digest repeatedly and continue updating the object.
This educational Python implementation does not promise constant-time code.
"""

from struct import Struct
from ._sha256 import rounds

_WORDS = Struct(">16I")
_DIGEST = Struct(">8I")
_MASK = 0xFFFFFFFF
_INITIAL = (0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
            0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19)
_K = (
    0x428A2F98, 0x71374491, 0xB5C0FBCF, 0xE9B5DBA5,
    0x3956C25B, 0x59F111F1, 0x923F82A4, 0xAB1C5ED5,
    0xD807AA98, 0x12835B01, 0x243185BE, 0x550C7DC3,
    0x72BE5D74, 0x80DEB1FE, 0x9BDC06A7, 0xC19BF174,
    0xE49B69C1, 0xEFBE4786, 0x0FC19DC6, 0x240CA1CC,
    0x2DE92C6F, 0x4A7484AA, 0x5CB0A9DC, 0x76F988DA,
    0x983E5152, 0xA831C66D, 0xB00327C8, 0xBF597FC7,
    0xC6E00BF3, 0xD5A79147, 0x06CA6351, 0x14292967,
    0x27B70A85, 0x2E1B2138, 0x4D2C6DFC, 0x53380D13,
    0x650A7354, 0x766A0ABB, 0x81C2C92E, 0x92722C85,
    0xA2BFE8A1, 0xA81A664B, 0xC24B8B70, 0xC76C51A3,
    0xD192E819, 0xD6990624, 0xF40E3585, 0x106AA070,
    0x19A4C116, 0x1E376C08, 0x2748774C, 0x34B0BCB5,
    0x391C0CB3, 0x4ED8AA4A, 0x5B9CCA4F, 0x682E6FF3,
    0x748F82EE, 0x78A5636F, 0x84C87814, 0x8CC70208,
    0x90BEFFFA, 0xA4506CEB, 0xBEF9A3F7, 0xC67178F2,
)


class SHA256:
    """Incremental SHA-256; update accepts bytes and returns None."""

    block_size = 64
    digest_size = 32
    name = "sha256"

    def __init__(self):
        self._state = list(_INITIAL)
        self._buffer = b""
        self._count = 0

    def copy(self):
        """Return an independent snapshot, including the incomplete block."""
        other = object.__new__(type(self))
        other._state = self._state.copy()
        other._buffer = self._buffer
        other._count = self._count
        return other

    def _compress(self, data, offset=0):
        words = list(_WORDS.unpack_from(data, offset)) + [0] * 48
        mask = _MASK
        for index in range(16, 64):
            x, y = words[index - 15], words[index - 2]
            # Lowercase sigma0 / sigma1: rotations and logical right shifts.
            s0 = ((x >> 7) | (x << 25)) ^ ((x >> 18) | (x << 14)) ^ (x >> 3)
            s1 = ((y >> 17) | (y << 15)) ^ ((y >> 19) | (y << 13)) ^ (y >> 10)
            words[index] = (words[index - 16] + s0 + words[index - 7] + s1) & mask
        rounds(self._state, words, _K)

    def update(self, data: bytes) -> None:
        """Consume bytes without retaining full input; reject >=2**64 bits."""
        if not isinstance(data, bytes):
            raise TypeError("data must be bytes")
        if self._count + len(data) > ((1 << 64) - 1) // 8:
            raise ValueError("SHA-256 message length must be less than 2**64 bits")
        self._count += len(data)
        view = memoryview(data)
        offset = 0
        if self._buffer:
            take = min(64 - len(self._buffer), len(data))
            self._buffer += view[:take].tobytes()
            offset = take
            if len(self._buffer) == 64:
                self._compress(self._buffer)
                self._buffer = b""
        end = offset + ((len(view) - offset) // 64) * 64
        for position in range(offset, end, 64):
            self._compress(view, position)
        if end < len(view):
            self._buffer = view[end:].tobytes()

    def digest(self) -> bytes:
        """Return 32 bytes, leaving the original state and byte count intact."""
        final = self.copy()
        tail = final._buffer + b"\x80"
        tail += bytes((56 - len(tail)) % 64)
        tail += (final._count * 8).to_bytes(8, "big")
        for offset in range(0, len(tail), 64):
            final._compress(tail, offset)
        return _DIGEST.pack(*final._state)

    def hexdigest(self) -> str:
        """Return exactly 64 lowercase hexadecimal characters."""
        return self.digest().hex()
