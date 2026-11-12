"""The dgst subcommand; mathematical hashing is kept in cryptocore.hash."""
import argparse
import sys

from .digest_io import check_output_path, digest_input, publish_text, stdout_text
from .hash.sha256 import SHA256
from .hash.sha3_256 import SHA3_256


def build_parser():
    parser = argparse.ArgumentParser(prog="cryptocore dgst", allow_abbrev=False)
    parser.add_argument("--algorithm", required=True, choices=("sha256", "sha3-256"))
    parser.add_argument("--input", required=True, help="Binary file, or - for binary stdin")
    parser.add_argument("--output", help="Write UTF-8 digest record instead of stdout")
    return parser


def main(argv):
    parser = build_parser()
    # Reject encryption/secret arguments without echoing supplied secret values.
    forbidden = {"--key", "--mode", "--encrypt", "--decrypt", "--iv", "--aad"}
    if any(token.split("=", 1)[0] in forbidden for token in argv):
        parser.error("Encryption arguments are not accepted by ordinary dgst")
    args = parser.parse_args(argv)
    try:
        check_output_path(args.input, args.output)
        context = SHA256() if args.algorithm == "sha256" else SHA3_256()
        result = digest_input(args.input, context)
        line = f"{result.hex()}  {args.input}\n"
        if args.output is None:
            stdout_text(line)
        else:
            publish_text(args.output, line)
    except (OSError, ValueError) as error:
        print(f"cryptocore: error: {error}", file=sys.stderr)
        return 1
    return 0
