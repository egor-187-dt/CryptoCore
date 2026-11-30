"""PBKDF2-HMAC-SHA256, RFC 2898/8018 section 5.2, using own HMAC only."""

from ..mac import HMAC
from ._common import _binary, _length, _wipe


def pbkdf2_hmac_sha256(password: bytes, salt: bytes, iterations: int, dklen: int) -> bytes:
    """Derive exactly dklen bytes. Empty password/salt are computational inputs.

    No Unicode conversion or hidden normalization. User-approved iteration
    range is 1..1000000 (2026-11-30); this is distinct from RFC's positive c.
    No library PBKDF2 is used. Auxiliary state does not grow with iterations.
    Output storage grows with dklen; valid huge requests may raise MemoryError.
    """
    result = keyed = first = mac = u = accumulator = None
    try:
        _binary(password, "Password")
        _binary(salt, "Salt")
        _length(dklen)
        if type(iterations) is not int:
            raise TypeError("Iterations must be an integer")
        if not 1 <= iterations <= 1000000:
            raise ValueError("Iterations must be between 1 and 1000000")
        # Allocate the requested output before doing expensive PRF work.
        result = bytearray(dklen)
        keyed = HMAC(password)
        first = keyed.copy()
        first.update(salt)
        for offset in range(0, dklen, 32):
            index = offset // 32 + 1
            mac = first.copy()
            mac.update(index.to_bytes(4, "big"))
            u = mac.digest()
            accumulator = int.from_bytes(u, "big")
            for _ in range(1, iterations):
                mac = keyed.copy()
                mac.update(u)
                u = mac.digest()
                accumulator ^= int.from_bytes(u, "big")
            take = min(32, dklen - offset)
            result[offset:offset + take] = accumulator.to_bytes(32, "big")[:take]
        return bytes(result)
    finally:
        _wipe(result)
        # Release our references, not the caller's inputs, argv, or all copies.
        password = salt = keyed = first = mac = u = accumulator = result = None
