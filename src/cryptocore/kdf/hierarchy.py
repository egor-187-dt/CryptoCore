"""Course-specified context/counter HMAC hierarchy, NOT RFC 5869 HKDF.

    T_i = HMAC-SHA256(master_key, UTF8(context) || INT32_BE(i)), i starts at 1.
    A shorter output for the same context is a prefix of a longer one.
"""

from ..mac import HMAC
from ._common import _binary, _length, _wipe


def derive_key(master_key: bytes, context: str, length: int) -> bytes:
    """Use distinct nonempty contexts for distinct purposes and a secret master.

    Unicode is UTF-8 without normalization. No absolute collision-freedom,
    entropy amplification, HKDF or SP800-108 compatibility is claimed.
    """
    result = prepared = mac = encoded = block = None
    try:
        _binary(master_key, "Master key")
        if not master_key:
            raise ValueError("Master key must not be empty")
        if not isinstance(context, str):
            raise TypeError("Context must be a string")
        if not context:
            raise ValueError("Context must not be empty")
        _length(length)
        encoded = context.encode("utf-8")
        result = bytearray(length)
        prepared = HMAC(master_key)
        prepared.update(encoded)
        for offset in range(0, length, 32):
            mac = prepared.copy()
            mac.update((offset // 32 + 1).to_bytes(4, "big"))
            block = mac.digest()
            take = min(32, length - offset)
            result[offset:offset + take] = block[:take]
        return bytes(result)
    finally:
        _wipe(result)
        master_key = context = encoded = prepared = mac = block = result = None
