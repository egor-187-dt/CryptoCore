"""Byte-oriented KDF validation and best-effort clearing of mutable output work."""

MAX_DKLEN = ((1 << 32) - 1) * 32
_ZERO_CHUNK = bytes(4096)


def _length(value: int) -> None:
    if type(value) is not int:
        raise TypeError("Derived key length must be an integer")
    if not 1 <= value <= MAX_DKLEN:
        raise ValueError("Derived key length must be positive and fit the 32-bit block counter")


def _binary(value, name):
    if not isinstance(value, bytes):
        raise TypeError(name + " must be bytes")


def _wipe(buffer):
    """Clear this mutable buffer only; immutable copies cannot be guaranteed erased."""
    if buffer is not None:
        for start in range(0, len(buffer), len(_ZERO_CHUNK)):
            size = min(len(_ZERO_CHUNK), len(buffer) - start)
            buffer[start:start + size] = _ZERO_CHUNK[:size]
