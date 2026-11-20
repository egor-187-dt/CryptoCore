"""Bounded parsing of the HMAC text record emitted by dgst."""
from pathlib import Path
import re

_MAX_RECORD_BYTES = 1024 * 1024


def read_expected_mac(path: str) -> bytes:
    """Read the first hex token, accepting UTF-8 BOM, whitespace and a filename.

    The filename is informational: the actual input is always --input. Only
    complete 256-bit tags are accepted. Oversized records fail before hashing.
    """
    with Path(path).open("rb") as stream:
        raw = stream.read(_MAX_RECORD_BYTES + 1)
    if len(raw) > _MAX_RECORD_BYTES:
        raise ValueError("Expected HMAC record exceeds 1 MiB")
    try:
        fields = raw.decode("utf-8-sig").split(maxsplit=1)
    except UnicodeDecodeError:
        raise ValueError("Expected HMAC record must be UTF-8") from None
    if not fields or re.fullmatch(r"[0-9a-fA-F]{64}", fields[0]) is None:
        raise ValueError("Expected HMAC must contain a full 64-digit hexadecimal tag")
    return bytes.fromhex(fields[0])
