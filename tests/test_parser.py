"""Comprehensive unit tests for Variant 11 configuration translator."""

import json
import tempfile
import unittest
from pathlib import Path

from src.cli import EXIT_FAILURE, EXIT_SUCCESS, main
from src.errors import ConfigSemanticError, ConfigSyntaxError
from src.parser import parse_config

OCTAL_755_DEC = 493
OCTAL_12_DEC = 10
OCTAL_777_DEC = 511
OCTAL_0_DEC = 0
OCTAL_200_DEC = 128


class TestVariant11Parser(unittest.TestCase):
    """Tests covering all syntax constructs, nesting, and error cases."""

    def test_octal_numbers(self) -> None:
        """Verify lowercase and uppercase octal literals convert to int."""
        self.assertEqual(parse_config("0o755"), OCTAL_755_DEC)
        self.assertEqual(parse_config("0O12"), OCTAL_12_DEC)
        self.assertEqual(parse_config("0o0"), OCTAL_0_DEC)

    def test_strings_and_escapes(self) -> None:
        """Verify single-quoted strings including empty and escaped text."""
        self.assertEqual(parse_config("'Это строка'"), "Это строка")
        self.assertEqual(parse_config("''"), "")
        self.assertEqual(parse_config(r"'it\'s ok'"), "it's ok")

    def test_comments_ignored(self) -> None:
        """Verify single-line and multi-line comments are stripped."""
        src = (
            "; Однострочный комментарий\n"
            "=begin\n"
            "Многострочный\n"
            "комментарий\n"
            "=end\n"
            "{ port : 0o777 ; inline\n}"
        )
        self.assertEqual(parse_config(src), {"port": OCTAL_777_DEC})

    def test_nested_dictionaries_and_trailing_comma(self) -> None:
        """Verify nested dictionaries and optional trailing commas."""
        src = (
            "{\n"
            "  server : {\n"
            "    host : 'localhost',\n"
            "    mode : 0o755,\n"
            "  },\n"
            "  empty : {}\n"
            "}"
        )
        expected = {
            "server": {"host": "localhost", "mode": OCTAL_755_DEC},
            "empty": {},
        }
        self.assertEqual(parse_config(src), expected)

    def test_constants_declaration_and_eval(self) -> None:
        """Verify constant declarations, chaining, and dict evaluation."""
        src = (
            "baseMode := 0o755\n"
            "aliasMode := ?[baseMode]\n"
            "meta := { author : 'admin', level : 0o12 }\n"
            "{\n"
            "  mode : ?[aliasMode],\n"
            "  info : ?[meta]\n"
            "}"
        )
        expected = {
            "mode": OCTAL_755_DEC,
            "info": {"author": "admin", "level": OCTAL_12_DEC},
        }
        self.assertEqual(parse_config(src), expected)

    def test_undefined_constant_raises(self) -> None:
        """Verify referencing an undeclared constant raises semantic error."""
        with self.assertRaises(ConfigSemanticError):
            parse_config("{ key : ?[missingConst] }")

    def test_syntax_errors(self) -> None:
        """Verify invalid octal, bad name, and malformed dict raise."""
        with self.assertRaises(ConfigSyntaxError):
            parse_config("{ 1badName : 0o10 }")
        with self.assertRaises(ConfigSyntaxError):
            parse_config("{ port : 0o89 }")
        with self.assertRaises(ConfigSyntaxError):
            parse_config("{ port : 'unclosed }")

    def test_cli_roundtrip_and_missing_file(self) -> None:
        """Verify CLI writes valid JSON and fails cleanly on bad input."""
        with tempfile.TemporaryDirectory() as tmpdir:
            in_file = Path(tmpdir) / "in.conf"
            out_file = Path(tmpdir) / "out.json"
            in_file.write_text(
                "limit := 0o200\n{ maxConn : ?[limit], name : 'app' }\n",
                encoding="utf-8",
            )
            code = main(["-i", str(in_file), "-o", str(out_file)])
            self.assertEqual(code, EXIT_SUCCESS)
            data = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(data, {"maxConn": OCTAL_200_DEC, "name": "app"})

            bad_code = main(["-i", str(Path(tmpdir) / "no.conf"), "-o", "x"])
            self.assertEqual(bad_code, EXIT_FAILURE)


if __name__ == "__main__":
    unittest.main()
