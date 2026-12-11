"""Custom exceptions for configuration language parsing and evaluation."""


class ConfigError(Exception):
    """Base exception for configuration translation errors."""


class ConfigSyntaxError(ConfigError):
    """Raised when lexical or syntactic analysis fails."""

    def __init__(self, message: str, line: int | None = None) -> None:
        """Initialize syntax error with optional line number."""
        self.line = line
        full_msg = (
            f"Syntax error at line {line}: {message}"
            if line is not None
            else f"Syntax error: {message}"
        )
        super().__init__(full_msg)


class ConfigSemanticError(ConfigError):
    """Raised when constant resolution or semantic validation fails."""
