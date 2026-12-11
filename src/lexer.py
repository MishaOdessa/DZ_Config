"""PLY-based lexical analyzer for Variant 11 configuration language."""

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

t_ASSIGN = r":="
t_CONST_OPEN = r"\?\["
t_RBRACKET = r"\]"
t_LBRACE = r"\{"
t_RBRACE = r"\}"
t_COLON = r":"
t_COMMA = r","
t_ignore = " \t\r"


def t_MULTILINE_COMMENT(token: lex.LexToken) -> None:
    r"=begin[\s\S]*?=end"
    token.lexer.lineno += token.value.count("\n")


def t_SINGLE_COMMENT(token: lex.LexToken) -> None:
    r";[^\n]*"


def t_OCTAL(token: lex.LexToken) -> lex.LexToken:
    r"0[oO][0-7]+"
    token.value = int(token.value, OCTAL_BASE)
    return token


def t_STRING(token: lex.LexToken) -> lex.LexToken:
    r"'([^'\\]|\\.)*'"
    raw = token.value[QUOTE_OFFSET:-QUOTE_OFFSET]
    token.value = raw.replace("\\'", "'").replace("\\\\", "\\")
    token.lexer.lineno += raw.count("\n")
    return token


def t_NAME(token: lex.LexToken) -> lex.LexToken:
    r"[a-zA-Z][a-zA-Z0-9]*"
    return token


def t_newline(token: lex.LexToken) -> None:
    r"\n+"
    token.lexer.lineno += len(token.value)


def t_error(token: lex.LexToken) -> None:
    """Handle illegal characters during lexical analysis."""
    bad_char = token.value[0]
    raise ConfigSyntaxError(f"Unexpected character '{bad_char}'", token.lineno)


def build_lexer() -> lex.Lexer:
    """Create and return a configured PLY lexer instance."""
    return lex.lex()
