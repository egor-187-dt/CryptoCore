"""Streaming digest IO and atomic UTF-8 result publication."""
from contextlib import nullcontext
import os
from pathlib import Path
import sys
import tempfile


def check_output_path(input_path: str, output_path: str | None) -> None:
    """Reject input/output aliases before reading or publishing a digest."""
    if output_path is None or input_path == "-":
        return
    source, output = Path(input_path), Path(output_path)
    if source.resolve() == output.resolve() or (
        output.exists() and os.path.samefile(source, output)
    ):
        raise ValueError("Input and output must be different files")


def digest_input(input_path: str, context, *, chunk_size: int = 65536) -> bytes:
    """Read a binary file (or '-' stdin) in bounded chunks into a hash/MAC."""
    if type(chunk_size) is not int or chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer")
    incoming = nullcontext(sys.stdin.buffer) if input_path == "-" else Path(input_path).open("rb")
    with incoming as stream:
        while data := stream.read(chunk_size):
            context.update(data)
    return context.digest()


def publish_text(output_path: str, text: str) -> None:
    """Publish UTF-8/LF text only after write, flush, fsync and close succeed."""
    destination = Path(output_path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                         dir=destination.parent, prefix=".cryptocore-",
                                         suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, destination)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def stdout_text(text: str) -> None:
    """Use the same UTF-8/LF bytes as an output file, including piped paths."""
    if hasattr(sys.stdout, "buffer"):
        sys.stdout.buffer.write(text.encode("utf-8"))
        sys.stdout.buffer.flush()
    else:
        sys.stdout.write(text)
