"""Custom exception hierarchy for PyOOP-Auditor.

All domain and operational errors inherit from ``PyOOPAuditorError`` so callers
can handle failures uniformly while preserving structured context.
"""

from __future__ import annotations

from typing import Any


class PyOOPAuditorError(Exception):
    """Base exception for all PyOOP-Auditor failures."""


class IngestionError(PyOOPAuditorError):
    """Raised when a target source path is missing, invalid, or unreadable."""

    def __init__(self, source_path: str, reason: str) -> None:
        """Initialize an ingestion error.

        Args:
            source_path: The target directory or file path provided by the caller.
            reason: Human-readable explanation of why ingestion failed.
        """
        self._source_path = str(source_path)
        self._reason = str(reason)
        super().__init__(f"Ingestion failed for '{self._source_path}': {self._reason}")

    @property
    def source_path(self) -> str:
        """Return the offending source path."""
        return self._source_path

    @property
    def reason(self) -> str:
        """Return the failure reason."""
        return self._reason


class ModuleParseError(PyOOPAuditorError):
    """Raised when a Python module cannot be decoded or parsed into an AST."""

    def __init__(self, file_path: str, line_number: int | None, reason: str) -> None:
        """Initialize a module parse error.

        Args:
            file_path: Path to the Python source file that failed to parse.
            line_number: One-based line number of the syntax error, if known.
            reason: Explanation of the syntax or decoding failure.
        """
        self._file_path = str(file_path)
        self._line_number = line_number
        self._reason = str(reason)
        location = (
            f"{self._file_path}:{self._line_number}"
            if self._line_number is not None
            else self._file_path
        )
        super().__init__(f"Failed to parse '{location}': {self._reason}")

    @property
    def file_path(self) -> str:
        """Return the path of the unparseable file."""
        return self._file_path

    @property
    def line_number(self) -> int | None:
        """Return the one-based line number where parsing failed, if available."""
        return self._line_number

    @property
    def reason(self) -> str:
        """Return the parse failure message."""
        return self._reason

    def to_dict(self) -> dict[str, Any]:
        """Serialize the parse error into a JSON-compatible dictionary.

        Returns:
            Dictionary containing file_path, line_number, and reason.
        """
        return {
            "file_path": self._file_path,
            "line_number": self._line_number,
            "reason": self._reason,
        }


class RuleEvaluationError(PyOOPAuditorError):
    """Raised when an audit rule fails unexpectedly during evaluation."""

    def __init__(self, rule_name: str, reason: str) -> None:
        """Initialize a rule evaluation error.

        Args:
            rule_name: Name of the audit rule that encountered an error.
            reason: Explanation of what failed during evaluation.
        """
        self._rule_name = str(rule_name)
        self._reason = str(reason)
        super().__init__(f"Rule '{self._rule_name}' failed: {self._reason}")

    @property
    def rule_name(self) -> str:
        """Return the name of the failing rule."""
        return self._rule_name

    @property
    def reason(self) -> str:
        """Return the evaluation failure reason."""
        return self._reason


class InvalidScoreError(PyOOPAuditorError):
    """Raised when a score or rule weight violates numeric domain bounds."""

    def __init__(self, value: Any, reason: str) -> None:
        """Initialize an invalid score error.

        Args:
            value: The rejected score or weight value.
            reason: Explanation of the validation failure.
        """
        self._value = value
        self._reason = str(reason)
        super().__init__(f"Invalid score/weight '{self._value!r}': {self._reason}")

    @property
    def value(self) -> Any:
        """Return the rejected value."""
        return self._value

    @property
    def reason(self) -> str:
        """Return the validation failure reason."""
        return self._reason
