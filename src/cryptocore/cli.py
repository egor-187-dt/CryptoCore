"""Command-line validation and orchestration; errors never expose keys."""

import argparse
import re
import sys

from .file_io import transform_file
from .modes import MODE_NAMES, create_context
from . import csprng


class _ArgumentParser(argparse.ArgumentParser):
    """Do not echo arbitrary argument values, which may contain secret keys."""

    def error(self, message):
        if message.startswith("unrecognized arguments:"):
            message = "Unrecognized arguments; see --help"
        elif message.startswith("argument ") and any(marker in message for marker in (": invalid choice:", ": ignored explicit argument")):
            message = message.split(":", 1)[0] + ": unsupported argument value; see --help"
        super().error(message)


def hex16(value: str) -> bytes:
    """Parse exactly 16 bytes of hex, without whitespace or text fallback."""
    if re.fullmatch(r"[0-9a-fA-F]{32}", value) is None:
        raise argparse.ArgumentTypeError("Expected exactly 32 hexadecimal characters (16 bytes)")
    return bytes.fromhex(value)


def hex_bytes(value: str) -> bytes:
    """Strict hex; empty AAD is valid, whitespace/text fallbacks are not."""
    if re.fullmatch(r"(?:[0-9a-fA-F]{2})*", value) is None:
        raise argparse.ArgumentTypeError("Expected an even-length hexadecimal string")
    return bytes.fromhex(value)


def build_parser() -> argparse.ArgumentParser:
    """Construct the supported CLI; reject abbreviations and unknown flags."""
    parser = _ArgumentParser(prog="cryptocore", allow_abbrev=False,
                                     epilog="Hashing: cryptocore dgst --help; key derivation: cryptocore derive --help")
    parser.add_argument("--algorithm", required=True, choices=("aes",))
    parser.add_argument("--mode", required=True, choices=MODE_NAMES + ("gcm",))
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument("--encrypt", action="store_true")
    operation.add_argument("--decrypt", action="store_true")
    parser.add_argument("--key", type=hex16, help="16-byte hex key; generated when omitted for encryption")
    parser.add_argument("--iv", type=hex_bytes, help="Decryption only: raw ciphertext without prefix; GCM nonce12, other IV16")
    parser.add_argument("--aad", type=hex_bytes, default=None, help="GCM only: optional hex associated data")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Return 0 on success, 1 for operation failures, argparse uses 2 for usage."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "dgst":
        from .dgst import main as digest_main
        return digest_main(argv[1:])
    if argv and argv[0] == "derive":
        from .derive import main as derive_main
        del argv[0]  # This is our private copy, never sys.argv/caller's list.
        return derive_main(argv)
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.iv is not None and (args.encrypt or args.mode == "ecb"):
        parser.error("--iv is accepted only for non-ECB decryption")
    if args.iv is not None and len(args.iv) != (12 if args.mode == "gcm" else 16):
        parser.error("Incorrect IV/nonce length for selected mode")
    if args.aad is not None and args.mode != "gcm":
        parser.error("--aad is accepted only for GCM")
    if args.decrypt and args.key is None:
        parser.error("--key is required for decryption")
    try:
        key = args.key
        if key is None:
            key = csprng.generate_random_bytes(16)
            print(f"[INFO] Generated random key: {key.hex()}", flush=True)
        elif len(set(key)) == 1 or all(
            (key[index] - key[index-1]) % 256 == 1 for index in range(1, 16)
        ) or all((key[index-1] - key[index]) % 256 == 1 for index in range(1, 16)):
            print("cryptocore: warning: supplied key has a weak repeating/sequential pattern", file=sys.stderr)
        if args.mode == "gcm":
            from .aead.file_io import transform_gcm_file
            nonce = csprng.generate_random_bytes(12) if args.encrypt else args.iv
            transform_gcm_file(args.input, args.output, key, args.encrypt, nonce, args.aad or b"")
            return 0
        iv = args.iv
        prefix = b""
        header_size = 0
        if args.mode != "ecb":
            if args.encrypt:
                iv = csprng.generate_random_bytes(16)
                prefix = iv
            elif iv is None:
                header_size = 16
        transform_file(
            args.input, args.output,
            lambda header: create_context(args.mode, key, args.encrypt, header if header_size else iv),
            header_size=header_size, output_prefix=prefix,
        )
    except (OSError, ValueError) as error:
        print(f"cryptocore: error: {error}", file=sys.stderr)
        return 1
    return 0
