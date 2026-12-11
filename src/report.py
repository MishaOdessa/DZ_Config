"""Human-readable report describing every step of the translation."""

import json
from typing import Any

from src.errors import ConfigError
from src.lexer import build_lexer

WIDTH = 60
HEAVY = "=" * WIDTH
LIGHT = "-" * WIDTH
TITLE = "Транслятор учебного конфигурационного языка -> JSON (вариант 11)"


def section(number: int, total: int, title: str) -> str:
    """Return a numbered section header line."""
    return f"\n[{number}/{total}] {title}\n{LIGHT}"


def dump(value: Any) -> str:
    """Render a value as compact JSON that keeps Cyrillic readable."""
    return json.dumps(value, ensure_ascii=False)


def format_source(text: str) -> str:
    """Return source text with line numbers."""
    lines = text.splitlines() or [""]
    return "\n".join(f"{num:>4} | {line}" for num, line in enumerate(lines, 1))


def show_token(token: Any) -> str:
    """Show a token value; octal numbers as 0o... with decimal value."""
    if token.type == "OCTAL":
        return f"{oct(token.value)}  (= {token.value})"
    return repr(token.value)


def format_tokens(text: str) -> str:
    """Return the token stream produced by the lexer, one token per line."""
    lexer = build_lexer()
    lexer.input(text)
    rows = [
        f"{tok.lineno:>4} | {tok.type:<10} {show_token(tok)}"
        for tok in lexer
    ]
    return "\n".join(rows) or "(лексем нет)"


def format_constants(
    constants: dict[str, Any],
    substitutions: list[tuple[int, str, Any]],
) -> str:
    """Describe declared constants and where they were substituted."""
    if not constants:
        return "Константы не объявлены."
    rows = ["Объявлено (имя := значение):"]
    rows += [f"  {name} := {dump(val)}" for name, val in constants.items()]
    rows.append("Подставлено (?[имя] -> значение):")
    rows += [
        f"  строка {line}: ?[{name}] -> {dump(val)}"
        for line, name, val in substitutions
    ] or ["  (ни одна константа не использована)"]
    return "\n".join(rows)


def build_report(
    input_name: str,
    output_name: str,
    text: str,
    parsed: Any,
    details: tuple[dict[str, Any], list[tuple[int, str, Any]]],
    verbose: bool = False,
) -> str:
    """Assemble the full report shown after a successful translation."""
    total = 4 if verbose else 3
    parts = [HEAVY, TITLE, HEAVY]
    parts.append(f"Входной файл : {input_name}\nВыходной файл: {output_name}")
    parts += [section(1, total, "Исходный текст"), format_source(text)]
    step = 2
    if verbose:
        parts += [section(step, total, "Лексемы"), format_tokens(text)]
        step += 1
    parts += [section(step, total, "Константы"), format_constants(*details)]
    parts += [
        section(step + 1, total, "Результат (JSON)"),
        json.dumps(parsed, ensure_ascii=False, indent=2),
        f"\nГотово: результат записан в {output_name}",
    ]
    return "\n".join(parts)


def format_error(exc: ConfigError, text: str, input_name: str) -> str:
    """Return an error message with the offending source line."""
    where = f"{input_name}, строка {exc.line}" if exc.line else input_name
    rows = [f"ОШИБКА в {where}", f"  {exc.reason}"]
    lines = text.splitlines()
    if exc.line and 0 < exc.line <= len(lines):
        rows += ["", f"{exc.line:>4} | {lines[exc.line - 1]}"]
    return "\n".join(rows)
