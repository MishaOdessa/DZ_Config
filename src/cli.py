"""Command-line interface for translating Variant 11 configs to JSON."""

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from src.errors import ConfigError
from src.parser import parse_config

EXIT_SUCCESS = 0
EXIT_FAILURE = 1
JSON_INDENT = 2


def build_arg_parser() -> argparse.ArgumentParser:
    """Build and configure the CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Translate Variant 11 configuration language to JSON."
    )
    parser.add_argument(
        "-i",
        "--input",
        required=True,
        help="Path to the input configuration file.",
    )
    parser.add_argument(
        "-o",
        "--output",
        required=True,
        help="Path to the output JSON file.",
    )
    return parser


def translate_file(input_path: Path, output_path: Path) -> None:
    """Read input config file, parse it, and write formatted JSON."""
    text = input_path.read_text(encoding="utf-8")
    parsed = parse_config(text)
    rendered = json.dumps(parsed, ensure_ascii=False, indent=JSON_INDENT)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(rendered + "\n", encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the configuration translator CLI."""
    args = build_arg_parser().parse_args(argv)
    input_path = Path(args.input)
    output_path = Path(args.output)
    try:
        translate_file(input_path, output_path)
    except (OSError, ConfigError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return EXIT_FAILURE
    return EXIT_SUCCESS


if __name__ == "__main__":
    raise SystemExit(main())
