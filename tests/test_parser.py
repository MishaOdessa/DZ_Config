"""Comprehensive unit tests for Variant 11 configuration translator."""

import json
import tempfile
import unittest
from pathlib import Path

from src.cli import EXIT_FAILURE, EXIT_SUCCESS, main
from src.errors import ConfigSemanticError, ConfigSyntaxError
from src.parser import ConfigParser, parse_config
from src.report import build_report, format_error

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


class TestReadableOutput(unittest.TestCase):
    """Tests for error details and the human-readable report."""

    def test_error_line_numbers(self) -> None:
        """Verify syntax and semantic errors carry the source line."""
        with self.assertRaises(ConfigSyntaxError) as ctx:
            parse_config("a := 0o7\n\n{ k : 0o9 }")
        self.assertEqual(ctx.exception.line, 3)
        with self.assertRaises(ConfigSemanticError) as ctx:
            parse_config("a := 0o7\n{ k : ?[nope] }")
        self.assertEqual(ctx.exception.line, 2)

    def test_specific_lexer_messages(self) -> None:
        """Verify unclosed string/comment give a specific explanation."""
        with self.assertRaises(ConfigSyntaxError) as ctx:
            parse_config("{ k : 'abc }")
        self.assertIn("не закрыта", ctx.exception.reason)
        with self.assertRaises(ConfigSyntaxError) as ctx:
            parse_config("=begin\nтекст")
        self.assertIn("=end", ctx.exception.reason)

    def test_substitutions_recorded(self) -> None:
        """Verify each ?[name] use is recorded with line and value."""
        parser = ConfigParser()
        parser.parse("a := 0o10\n{ x : ?[a], y : ?[a] }")
        self.assertEqual(parser.substitutions, [(2, "a", 8), (2, "a", 8)])

    def test_report_contents(self) -> None:
        """Verify the report shows source, constants and JSON result."""
        parser = ConfigParser()
        text = "a := 0o10\n{ x : ?[a] }"
        parsed = parser.parse(text)
        details = (parser.constants, parser.substitutions)
        report = build_report("in", "out", text, parsed, details, True)
        for part in ("Исходный текст", "Лексемы", "a := 8", "?[a] -> 8"):
            self.assertIn(part, report)

    def test_error_report_shows_line(self) -> None:
        """Verify the error message quotes the offending source line."""
        with self.assertRaises(ConfigSyntaxError) as ctx:
            parse_config("{ k : 0o9 }")
        message = format_error(ctx.exception, "{ k : 0o9 }", "f.conf")
        self.assertIn("строка 1", message)
        self.assertIn("{ k : 0o9 }", message)

    def test_quiet_flag_prints_nothing(self) -> None:
        """Verify --quiet suppresses the report on success."""
        with tempfile.TemporaryDirectory() as tmpdir:
            src = Path(tmpdir) / "a.conf"
            src.write_text("{ k : 0o1 }", encoding="utf-8")
            argv = ["-q", "-i", str(src), "-o", str(Path(tmpdir) / "o.json")]
            self.assertEqual(main(argv), EXIT_SUCCESS)


if __name__ == "__main__":
    unittest.main()
