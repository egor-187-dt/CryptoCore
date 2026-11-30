"""CLI derive; no password values in diagnostics, own KDF and binary key output."""

import argparse
import sys

from . import csprng
from .cli import hex_bytes
from .digest_io import stdout_text
from .kdf import pbkdf2_hmac_sha256
from .kdf._common import MAX_DKLEN
from .kdf_io import publish_key


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse may echo invalid choices/unknown tokens: never echo those
        # values because a password may have been passed in the wrong position.
        safe = "Invalid or unsupported derive arguments; see --help"
        for flag, detail in (
            ("--algorithm", "supports only pbkdf2"),
            ("--salt", "requires even-length hex without whitespace or prefixes"),
            ("--iterations", "requires an integer between 1 and 1000000"),
            ("--length", "requires a positive byte length within the 32-bit block-counter limit"),
            ("--password", "requires a string argument"),
            ("--output", "requires a nonempty output path"),
        ):
            if message.startswith("argument " + flag + ":"):
                safe = flag + " " + detail
                break
        if message.startswith("the following arguments are required:"):
            safe = "--password is required"
        super().error(safe)


def _positive(text):
    try:
        value = int(text, 10)
        if value <= 0:
            raise ValueError
        return value
    except ValueError:
        raise argparse.ArgumentTypeError("Expected a positive decimal integer") from None


def _length(text):
    value = _positive(text)
    if value > MAX_DKLEN:
        raise argparse.ArgumentTypeError("Derived key length exceeds the PBKDF2 limit")
    return value


def _iterations(text):
    value = _positive(text)
    if value > 1000000:
        raise argparse.ArgumentTypeError("Iterations exceed the agreed 1000000 maximum")
    return value


def _output(text):
    if not text:
        raise argparse.ArgumentTypeError("Expected a nonempty path")
    return text


def build_parser():
    parser = _Parser(prog="cryptocore derive", allow_abbrev=False)
    parser.add_argument("--password", required=True, help="UTF-8 password; visible in argv/shell history")
    parser.add_argument("--salt", type=hex_bytes, help="Strict hex; omitted generates 16 bytes; explicit empty is distinct")
    parser.add_argument("--iterations", type=_iterations, default=100000)
    parser.add_argument("--length", type=_length, default=32)
    parser.add_argument("--algorithm", choices=("pbkdf2",), default="pbkdf2")
    parser.add_argument("--output", type=_output, help="Raw key bytes; KEY_HEX and SALT_HEX are still printed")
    return parser


def main(argv):
    """Internal dispatcher owns argv; remove its references after parsing.

    This cannot erase the original caller/sys.argv strings or shell history.
    """
    args = password = salt = key = line = None
    try:
        args = build_parser().parse_args(argv)
        argv.clear()
        password = args.password.encode("utf-8")
        args.password = None
        salt = csprng.generate_random_bytes(16) if args.salt is None else args.salt
        key = pbkdf2_hmac_sha256(password, salt, args.iterations, args.length)
        password = None
        line = f"{key.hex()}  {salt.hex()}\n"
        if args.output is not None:
            publish_key(args.output, key)
        stdout_text(line)
        return 0
    except UnicodeError:
        print("cryptocore: error: password cannot be encoded as UTF-8", file=sys.stderr)
    except MemoryError:
        print("cryptocore: error: insufficient memory for requested key derivation", file=sys.stderr)
    except OSError:
        print("cryptocore: error: key output or random salt operation failed", file=sys.stderr)
    except (TypeError, ValueError):
        print("cryptocore: error: key derivation parameters are invalid", file=sys.stderr)
    finally:
        argv.clear()
        if args is not None:
            args.password = None
        password = salt = key = line = args = None
    return 1
