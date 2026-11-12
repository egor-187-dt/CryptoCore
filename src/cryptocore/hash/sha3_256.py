"""Byte-oriented SHA3-256, FIPS 202: Keccak-f[1600], r=1088, c=512.

Lanes are indexed x+5*y and serialized little-endian. The SHA-3 delimited
suffix is 0x06, not the 0x01 used by the different Keccak-256 algorithm.
"""
from struct import Struct
from ._keccak import permute

_MASK = (1 << 64) - 1
_RATE_WORDS = Struct("<17Q")
_OUTPUT = Struct("<4Q")
_RHO = (0, 1, 62, 28, 27, 36, 44, 6, 55, 20, 3, 10, 43, 25, 39,
        41, 45, 15, 21, 8, 18, 2, 61, 56, 14)
_RC = (0x0000000000000001, 0x0000000000008082, 0x800000000000808A,
       0x8000000080008000, 0x000000000000808B, 0x0000000080000001,
       0x8000000080008081, 0x8000000000008009, 0x000000000000008A,
       0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
       0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
       0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
       0x000000000000800A, 0x800000008000000A, 0x8000000080008081,
       0x8000000000008080, 0x0000000080000001, 0x8000000080008008)


class SHA3_256:
    """Streaming SHA3-256 with non-destructive digest and at most 135 tail bytes."""
    block_size = 136
    digest_size = 32
    name = "sha3-256"

    def __init__(self):
        self._state = [0] * 25
        self._buffer = b""

    def copy(self):
        other = object.__new__(type(self))
        other._state = self._state.copy()
        other._buffer = self._buffer
        return other

    def _absorb(self, data, offset=0):
        for index, word in enumerate(_RATE_WORDS.unpack_from(data, offset)):
            self._state[index] ^= word
        permute(self._state, _RC)

    def update(self, data: bytes) -> None:
        if not isinstance(data, bytes):
            raise TypeError("data must be bytes")
        view = memoryview(data)
        offset = 0
        if self._buffer:
            take = min(136 - len(self._buffer), len(data))
            self._buffer += view[:take].tobytes()
            offset = take
            if len(self._buffer) == 136:
                self._absorb(self._buffer)
                self._buffer = b""
        end = offset + ((len(view) - offset) // 136) * 136
        for position in range(offset, end, 136):
            self._absorb(view, position)
        if end < len(view):
            self._buffer = view[end:].tobytes()

    def digest(self) -> bytes:
        final = self.copy()
        tail = bytearray(final._buffer + b"\x06")
        tail.extend(bytes(136 - len(tail)))
        tail[-1] |= 0x80
        final._absorb(tail)
        # 256 output bits fit within the first 1088-bit squeeze block.
        return _OUTPUT.pack(*final._state[:4])

    def hexdigest(self) -> str:
        return self.digest().hex()
