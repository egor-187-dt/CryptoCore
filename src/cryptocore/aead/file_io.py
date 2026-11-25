"""GCM file operations: ciphertext snapshot, authenticate, then publish."""
import os
from pathlib import Path
import tempfile

from . import AuthenticationError
from ..modes.gcm import GCMEncryptor, GCMDecryptor


def transform_gcm_file(input_path, output_path, key: bytes, encrypt: bool,
                       nonce: bytes | None, aad: bytes = b"", *, chunk_size: int = 65536):
    """C05: nonce=None reads prefix12; explicit nonce reads raw C||tag16.

    Encryption receives a generated nonce12 and writes nonce12||C||tag16.
    No destination or plaintext temporary file is created before verification.
    """
    if type(chunk_size) is not int or not 1 <= chunk_size <= 65536:
        raise ValueError("chunk_size must be between 1 and 65536")
    if nonce is not None and (not isinstance(nonce, bytes) or len(nonce) != 12):
        raise ValueError("GCM file nonce must contain 12 bytes")
    if encrypt and nonce is None:
        raise ValueError("GCM file encryption requires a generated nonce")
    source, destination = Path(input_path), Path(output_path)
    if source.resolve() == destination.resolve() or (
        destination.exists() and os.path.samefile(source, destination)
    ):
        raise ValueError("Input and output must be different files")
    temporary = None

    def publish(writer):
        nonlocal temporary
        with tempfile.NamedTemporaryFile(mode="wb", dir=destination.parent,
                                        prefix=".cryptocore-", suffix=".tmp", delete=False) as outgoing:
            temporary = Path(outgoing.name)
            writer(outgoing)
            outgoing.flush()
            os.fsync(outgoing.fileno())
        os.replace(temporary, destination)
        temporary = None

    def write(outgoing, data):
        if outgoing.write(data) != len(data):
            raise OSError("Incomplete output write")

    try:
        with source.open("rb") as incoming:
            if encrypt:
                context = GCMEncryptor(key, nonce)
                context.update_aad(aad)

                def write_encrypted(outgoing):
                    write(outgoing, nonce)
                    while chunk := incoming.read(chunk_size):
                        write(outgoing, context.update(chunk))
                    write(outgoing, context.finalize())

                publish(write_encrypted)
            else:
                if nonce is None:
                    nonce = incoming.read(12)
                    if len(nonce) != 12:
                        raise AuthenticationError()
                with GCMDecryptor(key, nonce) as context:
                    context.update_aad(aad)
                    tail = b""
                    while chunk := incoming.read(chunk_size):
                        combined = tail + chunk
                        if len(combined) > 16:
                            context.update(combined[:-16])
                        tail = combined[-16:]
                    context.finalize(tail)

                    def write_plaintext(outgoing):
                        while chunk := context.read(chunk_size):
                            write(outgoing, chunk)

                    publish(write_plaintext)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
