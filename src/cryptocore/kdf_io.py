"""Binary derived-key publication using the existing temp/fsync/replace pattern.

    Kept separate so the previously measured digest/HMAC IO is unchanged.
"""

import os
from pathlib import Path
import tempfile


def publish_key(output_path: str, key: bytes) -> None:
    """Publish exactly key bytes; preserve existing output on write/flush errors."""
    destination = Path(output_path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", dir=destination.parent,
                                         prefix=".cryptocore-", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            view = memoryview(key)
            for start in range(0, len(view), 65536):
                part = view[start:start + 65536]
                if stream.write(part) != len(part):
                    raise OSError("Incomplete key output write")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, destination)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
