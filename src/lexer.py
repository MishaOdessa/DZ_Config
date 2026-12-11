"""PLY-based lexical analyzer for Variant 11 configuration language."""

import re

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


def describe_bad_input(rest: str) -> str:
    """Explain in Russian why the text at the lexer position is invalid."""
    if re.match(r"0[oO]", rest):
        return "Неверное восьмеричное число: после 0o нужны цифры 0-7"
    if rest.startswith("'"):
        return "Строка не закрыта: не найдена закрывающая кавычка '"
    if rest.startswith("=begin"):
        return "Многострочный комментарий не закрыт: не найден =end"
    return f"Недопустимый символ '{rest[0]}'"


def t_error(token: lex.LexToken) -> None:
    """Handle illegal characters during lexical analysis."""
    rest = token.lexer.lexdata[token.lexpos:]
    raise ConfigSyntaxError(describe_bad_input(rest), token.lineno)


def build_lexer() -> lex.Lexer:
    """Create and return a configured PLY lexer instance."""
    return lex.lex()
