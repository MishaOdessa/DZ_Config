"""Command-line interface for translating Variant 11 configs to JSON."""

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from src.errors import ConfigError
from src.parser import ConfigParser
from src.report import build_report, format_error

EXIT_SUCCESS = 0
EXIT_FAILURE = 1
JSON_INDENT = 2


def build_arg_parser() -> argparse.ArgumentParser:
    """Build and configure the CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Translate Variant 11 configuration language to JSON."
    )
    parser.add_argument(
        "-i", "--input", required=True,
        help="Path to the input configuration file.",
    )
    parser.add_argument(
        "-o", "--output", required=True,
        help="Path to the output JSON file.",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true",
        help="Also show the token stream produced by the lexer.",
    )
    parser.add_argument(
        "-q", "--quiet", action="store_true",
        help="Print nothing on success (errors are still reported).",
    )
    return parser


def translate_text(
    text: str,
    names: tuple[str, str],
    output_path: Path,
    verbose: bool = False,
) -> str:
    """Parse config text, write JSON, and return a text report."""
    parser = ConfigParser()
    parsed = parser.parse(text)
    rendered = json.dumps(parsed, ensure_ascii=False, indent=JSON_INDENT)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(rendered + "\n", encoding="utf-8")
    details = (parser.constants, parser.substitutions)
    return build_report(*names, text, parsed, details, verbose)


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the configuration translator CLI."""
    args = build_arg_parser().parse_args(argv)
    text = ""
    try:
        text = Path(args.input).read_text(encoding="utf-8")
        report = translate_text(
            text, (args.input, args.output), Path(args.output), args.verbose
        )
    except ConfigError as exc:
        print(format_error(exc, text, args.input), file=sys.stderr)
        return EXIT_FAILURE
    except OSError as exc:
        print(f"ОШИБКА: {exc}", file=sys.stderr)
        return EXIT_FAILURE
    if not args.quiet:
        print(report)
    return EXIT_SUCCESS


if __name__ == "__main__":
    raise SystemExit(main())
