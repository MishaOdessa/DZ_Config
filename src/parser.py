"""PLY-based parser and translator for Variant 11 configuration language."""

from typing import Any

import ply.yacc as yacc

from src.errors import ConfigSemanticError, ConfigSyntaxError
from src.lexer import build_lexer, tokens

__all__ = ["ConfigParser", "parse_config", "tokens"]


class ConfigParser:
    """Parser and evaluator translating Variant 11 config text to Python."""

    tokens = tokens

    def __init__(self) -> None:
        """Initialize constant table, lexer, and PLY yacc parser."""
        self.constants: dict[str, Any] = {}
        self.substitutions: list[tuple[int, str, Any]] = []
        self.lexer = build_lexer()
        self.parser = yacc.yacc(
            module=self,
            write_tables=False,
            debug=False,
        )

    def parse(self, text: str) -> Any:
        """Parse configuration text and return evaluated Python structure."""
        self.constants = {}
        self.substitutions = []
        self.lexer.lineno = 1
        result = self.parser.parse(text, lexer=self.lexer)
        return {} if result is None else result

    def p_program_with_value(self, prod: yacc.YaccProduction) -> None:
        """program : decl_list value"""
        prod[0] = prod[2]

    def p_program_decls_only(self, prod: yacc.YaccProduction) -> None:
        """program : decl_list"""
        prod[0] = {}

    def p_decl_list_step(self, prod: yacc.YaccProduction) -> None:
        """decl_list : decl_list const_decl"""
        prod[0] = None

    def p_decl_list_empty(self, prod: yacc.YaccProduction) -> None:
        """decl_list : empty"""
        prod[0] = None

    def p_const_decl(self, prod: yacc.YaccProduction) -> None:
        """const_decl : name assign value"""
        self.constants[prod[1]] = prod[3]

    def p_value_octal(self, prod: yacc.YaccProduction) -> None:
        """value : octal"""
        prod[0] = prod[1]

    def p_value_string(self, prod: yacc.YaccProduction) -> None:
        """value : string"""
        prod[0] = prod[1]

    def p_value_dict(self, prod: yacc.YaccProduction) -> None:
        """value : dict_expr"""
        prod[0] = prod[1]

    def p_value_const_eval(self, prod: yacc.YaccProduction) -> None:
        """value : const_open name rbracket"""
        name = prod[2]
        if name not in self.constants:
            raise ConfigSemanticError(
                f"Константа '{name}' не объявлена (ожидалось: {name} := ...)",
                prod.lineno(2),
            )
        prod[0] = self.constants[name]
        self.substitutions.append((prod.lineno(2), name, prod[0]))

    def p_dict_empty(self, prod: yacc.YaccProduction) -> None:
        """dict_expr : lbrace rbrace"""
        prod[0] = {}

    def p_dict_filled(self, prod: yacc.YaccProduction) -> None:
        """dict_expr : lbrace dict_items rbrace"""
        prod[0] = prod[2]

    def p_dict_filled_trailing_comma(self, prod: yacc.YaccProduction) -> None:
        """dict_expr : lbrace dict_items comma rbrace"""
        prod[0] = prod[2]

    def p_dict_items_single(self, prod: yacc.YaccProduction) -> None:
        """dict_items : dict_item"""
        key, val = prod[1]
        prod[0] = {key: val}

    def p_dict_items_many(self, prod: yacc.YaccProduction) -> None:
        """dict_items : dict_items comma dict_item"""
        mapping = dict(prod[1])
        key, val = prod[3]
        mapping[key] = val
        prod[0] = mapping

    def p_dict_item(self, prod: yacc.YaccProduction) -> None:
        """dict_item : name colon value"""
        prod[0] = (prod[1], prod[3])

    def p_empty(self, prod: yacc.YaccProduction) -> None:
        """empty :"""
        prod[0] = None

    def p_error(self, token: Any) -> None:
        """Raise descriptive syntax error on unexpected token or EOF."""
        if token is None:
            raise ConfigSyntaxError("Неожиданный конец файла")
        raise ConfigSyntaxError(
            f"Неожиданная лексема '{token.value}' ({token.type})",
            token.lineno,
        )


def parse_config(text: str) -> Any:
    """Convenience function to parse Variant 11 configuration text."""
    return ConfigParser().parse(text)
