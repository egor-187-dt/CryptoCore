"""The dgst subcommand; mathematical hashing is kept in cryptocore.hash."""
import argparse
import re
import sys

from .digest_io import check_output_path, digest_input, publish_text, stdout_text
from .hash.sha256 import SHA256
from .hash.sha3_256 import SHA3_256
from .mac import HMAC
from .mac_io import read_expected_mac
from .cli import _ArgumentParser


def build_parser():
    parser = _ArgumentParser(prog="cryptocore dgst", allow_abbrev=False)
    parser.add_argument("--algorithm", choices=("sha256", "sha3-256"),
                        help="Required for hashing; defaults to sha256 with --hmac")
    parser.add_argument("--input", required=True, help="Binary file, or - for binary stdin")
    parser.add_argument("--hmac", action="store_true", help="Compute HMAC-SHA256")
    parser.add_argument("--key", help="HMAC key as an even-length hexadecimal string")
    result = parser.add_mutually_exclusive_group()
    result.add_argument("--output", help="Write UTF-8 digest record instead of stdout")
    result.add_argument("--verify", help="Verify an HMAC record instead of generating one")
    return parser


def main(argv):
    parser = build_parser()
    # Reject encryption/secret arguments without echoing supplied secret values.
    forbidden = {"--mode", "--encrypt", "--decrypt", "--iv", "--aad"}
    if "--hmac" not in argv:
        forbidden.update(("--key", "--verify"))
    if any(token.split("=", 1)[0] in forbidden for token in argv):
        parser.error("Encryption arguments are not accepted by ordinary dgst")
    args = parser.parse_args(argv)
    if args.hmac:
        if args.algorithm not in (None, "sha256"):
            parser.error("HMAC supports only --algorithm sha256")
        if args.key is None:
            parser.error("--key is required with --hmac")
        if re.fullmatch(r"(?:[0-9a-fA-F]{2})*", args.key) is None:
            parser.error("--key must contain an even number of hexadecimal digits")
        args.algorithm = "sha256"
    elif args.algorithm is None:
        parser.error("--algorithm is required for ordinary dgst")
    try:
        check_output_path(args.input, args.output)
        expected = read_expected_mac(args.verify) if args.verify is not None else None
        context = HMAC(bytes.fromhex(args.key)) if args.hmac else (
            SHA256() if args.algorithm == "sha256" else SHA3_256())
        result = digest_input(args.input, context)
        if expected is not None:
            if not context.verify(expected):
                print("[ERROR] HMAC verification failed", file=sys.stderr)
                return 1
            stdout_text("[OK] HMAC verification successful\n")
            return 0
        separator = " " if args.hmac else "  "
        line = f"{result.hex()}{separator}{args.input}\n"
        if args.output is None:
            stdout_text(line)
        else:
            publish_text(args.output, line)
    except (OSError, ValueError) as error:
        print(f"cryptocore: error: {error}", file=sys.stderr)
        return 1
    return 0
