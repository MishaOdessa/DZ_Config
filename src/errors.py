"""Custom exceptions for configuration language parsing and evaluation."""


class ConfigError(Exception):
    """Base exception for configuration translation errors."""

    def __init__(self, message: str, line: int | None = None) -> None:
        """Store the message and the optional source line number."""
        self.line = line
        self.reason = message
        super().__init__(message)


class ConfigSyntaxError(ConfigError):
    """Raised when lexical or syntactic analysis fails."""


class ConfigSemanticError(ConfigError):
    """Raised when constant resolution or semantic validation fails."""
