"""PLY-based lexical analyzer for Variant 11 configuration language.

PLY looks up lexer rules by the ``t_`` name prefix. To keep every
identifier in this module PEP8-compliant, the rules are written as
snake_case functions and registered under their PLY names in ``RULES``.
"""

import re
import types

import ply.lex as lex

from src.errors import ConfigSyntaxError

OCTAL_BASE = 8
QUOTE_OFFSET = 1

tokens = (
    "ASSIGN",
    "CONST_OPEN",
    "RBRACKET",
    "LBRACE",
    "RBRACE",
    "COLON",
    "COMMA",
    "OCTAL",
    "STRING",
    "NAME",
)


@lex.TOKEN(r"=begin[\s\S]*?=end")
def skip_multiline_comment(token: lex.LexToken) -> None:
    """Skip a multi-line comment, counting the lines it spans."""
    token.lexer.lineno += token.value.count("\n")


@lex.TOKEN(r";[^\n]*")
def skip_single_comment(token: lex.LexToken) -> None:
    """Skip a single-line comment."""


@lex.TOKEN(r"0[oO][0-7]+")
def read_octal(token: lex.LexToken) -> lex.LexToken:
    """Convert an octal literal to an integer."""
    token.value = int(token.value, OCTAL_BASE)
    return token


@lex.TOKEN(r"'([^'\\]|\\.)*'")
def read_string(token: lex.LexToken) -> lex.LexToken:
    """Strip quotes from a string literal and unescape it."""
    raw = token.value[QUOTE_OFFSET:-QUOTE_OFFSET]
    token.value = raw.replace("\\'", "'").replace("\\\\", "\\")
    token.lexer.lineno += raw.count("\n")
    return token


@lex.TOKEN(r"[a-zA-Z][a-zA-Z0-9]*")
def read_name(token: lex.LexToken) -> lex.LexToken:
    """Return an identifier token."""
    return token


@lex.TOKEN(r"\n+")
def count_newlines(token: lex.LexToken) -> None:
    """Track line numbers on line breaks."""
    token.lexer.lineno += len(token.value)


def describe_bad_input(rest: str) -> str:
    """Explain in Russian why the text at the lexer position is invalid."""
    if re.match(r"0[oO]", rest):
        return "Неверное восьмеричное число: после 0o нужны цифры 0-7"
    if rest.startswith("'"):
        return "Строка не закрыта: не найдена закрывающая кавычка '"
    if rest.startswith("=begin"):
        return "Многострочный комментарий не закрыт: не найден =end"
    return f"Недопустимый символ '{rest[0]}'"


def report_bad_input(token: lex.LexToken) -> None:
    """Handle illegal characters during lexical analysis."""
    rest = token.lexer.lexdata[token.lexpos:]
    raise ConfigSyntaxError(describe_bad_input(rest), token.lineno)


RULES = {
    "t_MULTILINE_COMMENT": skip_multiline_comment,
    "t_SINGLE_COMMENT": skip_single_comment,
    "t_OCTAL": read_octal,
    "t_STRING": read_string,
    "t_NAME": read_name,
    "t_newline": count_newlines,
    "t_error": report_bad_input,
    "t_ASSIGN": r":=",
    "t_CONST_OPEN": r"\?\[",
    "t_RBRACKET": r"\]",
    "t_LBRACE": r"\{",
    "t_RBRACE": r"\}",
    "t_COLON": r":",
    "t_COMMA": r",",
    "t_ignore": " \t\r",
}


def build_lexer() -> lex.Lexer:
    """Create and return a configured PLY lexer instance."""
    namespace = types.SimpleNamespace(
        tokens=tokens, __module__=__name__, **RULES
    )
    return lex.lex(module=namespace)
