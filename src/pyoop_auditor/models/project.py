"""Encapsulated project container aggregating parsed modules and parse warnings."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pyoop_auditor.exceptions import ModuleParseError
from pyoop_auditor.models.metadata import ClassMetadata, ParsedModule


class CodebaseProject:
    """Encapsulated representation of an analyzed Python codebase.

    Internal state (``_root_path``, ``_modules``, ``_parse_errors``) is protected
    and exposed through read-only properties and validated mutator methods.
    """

    def __init__(self, root_path: Path | str) -> None:
        """Initialize an empty codebase project container.

        Args:
            root_path: Root directory or file path of the audited codebase.
        """
        self._root_path = Path(root_path).resolve()
        self._modules: list[ParsedModule] = []
        self._parse_errors: list[ModuleParseError] = []

    @property
    def root_path(self) -> Path:
        """Return the resolved root path of the project."""
        return self._root_path

    @property
    def modules(self) -> tuple[ParsedModule, ...]:
        """Return an immutable snapshot of parsed modules."""
        return tuple(self._modules)

    @property
    def parse_errors(self) -> tuple[ModuleParseError, ...]:
        """Return an immutable snapshot of non-fatal parse errors."""
        return tuple(self._parse_errors)

    @property
    def all_classes(self) -> tuple[ClassMetadata, ...]:
        """Return all classes across every successfully parsed module."""
        classes: list[ClassMetadata] = []
        for module in self._modules:
            classes.extend(module.classes)
        return tuple(classes)

    @property
    def total_files(self) -> int:
        """Return total number of discovered Python files (parsed + failed)."""
        return len(self._modules) + len(self._parse_errors)

    def add_module(self, module: ParsedModule) -> None:
        """Validate and register a parsed module.

        Args:
            module: Parsed module instance to add.

        Raises:
            TypeError: If ``module`` is not an instance of ``ParsedModule``.
        """
        if not isinstance(module, ParsedModule):
            raise TypeError(f"Expected ParsedModule, got {type(module).__name__}.")
        self._modules.append(module)

    def record_parse_error(self, error: ModuleParseError) -> None:
        """Validate and record a non-fatal module parse error.

        Args:
            error: ``ModuleParseError`` captured during AST parsing.

        Raises:
            TypeError: If ``error`` is not an instance of ``ModuleParseError``.
        """
        if not isinstance(error, ModuleParseError):
            raise TypeError(f"Expected ModuleParseError, got {type(error).__name__}.")
        self._parse_errors.append(error)

    def to_dict(self) -> dict[str, Any]:
        """Serialize project summary metadata to a JSON-compatible dictionary.

        Returns:
            Dictionary summarizing project path, counts, and parsed modules.
        """
        return {
            "root_path": str(self._root_path),
            "total_files": self.total_files,
            "parsed_modules_count": len(self._modules),
            "parse_errors_count": len(self._parse_errors),
            "total_classes": len(self.all_classes),
            "modules": [module.to_dict() for module in self._modules],
        }
