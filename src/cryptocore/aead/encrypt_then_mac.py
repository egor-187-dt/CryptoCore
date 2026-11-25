"""Minimal library-only EtM composition, user clarification C18 (2026-11-25).

The canonical MAC encoding extends m6's simplified C||AAD formula. It is NOT
a standardized wire protocol or a key-committing construction. Only callers
who already hold independently generated Ke and Km should use this API.
"""
from ..mac import HMAC
from ..modes import create_context, MODE_NAMES
from . import AuthenticationError

DOMAIN = b"CryptoCore-EtM\x00\x01"
_MODE_IDS = {"ecb": 1, "cbc": 2, "cfb": 3, "ofb": 4, "ctr": 5}
_MAX_HASH_BYTES = ((1 << 64) - 1) // 8


def _validate(mode, iv, ciphertext, aad):
    if mode not in _MODE_IDS:
        raise ValueError("EtM requires a supported block cipher mode")
    if not all(isinstance(value, bytes) for value in (iv, ciphertext, aad)):
        raise TypeError("IV, ciphertext and AAD must be bytes")
    if len(iv) != (0 if mode == "ecb" else 16):
        raise ValueError("Incorrect IV length for EtM mode")
    # SHA256's 64-bit bit count includes HMAC's 64-byte inner pad.
    encoded_bytes = len(DOMAIN) + 2 + len(iv) + 16 + len(ciphertext) + len(aad)
    if encoded_bytes + 64 > _MAX_HASH_BYTES:
        raise ValueError("EtM authenticated input exceeds HMAC-SHA256 length limit")


def canonical_parts(mode: str, iv: bytes, ciphertext: bytes, aad: bytes):
    """Yield DOMAIN|mode:u8|ivlen:u8|IV|clen:u64be|C|alen:u64be|AAD.

    Returned pieces are fed to the own streaming HMAC, not concatenated into
    a second complete copy. Length units are bytes. Mode IDs are fixed 1..5.
    """
    _validate(mode, iv, ciphertext, aad)
    yield DOMAIN
    yield bytes((_MODE_IDS[mode], len(iv)))
    yield iv
    yield len(ciphertext).to_bytes(8)
    yield ciphertext
    yield len(aad).to_bytes(8)
    yield aad


class EncryptThenMAC:
    """One-shot bytes API, full HMAC tag32, no new file format or CLI.

    A valid tag authenticates the tuple under Km. Like ordinary EtM, this
    does not guarantee detection of using a wrong Ke with the correct Km.
    Key independence is a provisioning obligation, not an entropy test.
    """

    def __init__(self, encryption_key: bytes, mac_key: bytes, mode: str = "ctr"):
        if not isinstance(encryption_key, bytes) or len(encryption_key) != 16:
            raise ValueError("EtM AES key must contain 16 bytes")
        if not isinstance(mac_key, bytes) or len(mac_key) != 32:
            raise ValueError("EtM MAC key must contain 32 independent bytes")
        if mode not in _MODE_IDS:
            raise ValueError("Unsupported EtM mode")
        self._encryption_key, self._mac_key, self.mode = encryption_key, mac_key, mode

    def _tag(self, iv, ciphertext, aad):
        mac = HMAC(self._mac_key)
        for part in canonical_parts(self.mode, iv, ciphertext, aad):
            # Keep each hash update bounded even for the one-shot bytes API.
            for start in range(0, len(part), 65536):
                mac.update(part[start:start + 65536])
        return mac

    def encrypt(self, plaintext: bytes, iv: bytes, aad: bytes = b"") -> bytes:
        if not isinstance(plaintext, bytes):
            raise TypeError("Plaintext must be bytes")
        _validate(self.mode, iv, plaintext, aad)
        context = create_context(self.mode, self._encryption_key, True, iv or None)
        ciphertext = context.update(plaintext) + context.finalize()
        return ciphertext + self._tag(iv, ciphertext, aad).digest()

    def decrypt(self, data: bytes, iv: bytes, aad: bytes = b"") -> bytes:
        if not isinstance(data, bytes):
            raise TypeError("EtM result must be bytes")
        if len(data) < 32:
            raise AuthenticationError()
        ciphertext, tag = data[:-32], data[-32:]
        if not self._tag(iv, ciphertext, aad).verify(tag):
            raise AuthenticationError()
        # The immutable bytes authenticated above are the exact bytes decrypted.
        try:
            context = create_context(self.mode, self._encryption_key, False, iv or None)
            return context.update(ciphertext) + context.finalize()
        except ValueError:
            raise AuthenticationError() from None
