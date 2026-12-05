"""Local filesystem directory ingestor for discovering Python source files."""

from __future__ import annotations

import os
from pathlib import Path

from pyoop_auditor.exceptions import IngestionError
from pyoop_auditor.ingestion.base import BaseIngestor


class LocalDirectoryIngestor(BaseIngestor):
    """Recursively scans a local directory for ``.py`` files while skipping virtualenvs and caches."""

    _DEFAULT_IGNORED_DIRS = frozenset(
        {
            ".git",
            "__pycache__",
            "venv",
            ".venv",
            "env",
            "node_modules",
            "build",
            "dist",
        }
    )

    def __init__(self, ignored_dirs: frozenset[str] | set[str] | None = None) -> None:
        """Initialize the local directory ingestor.

        Args:
            ignored_dirs: Optional custom set of directory names to exclude.
        """
        self._ignored_dirs = (
            frozenset(ignored_dirs)
            if ignored_dirs is not None
            else self._DEFAULT_IGNORED_DIRS
        )

    @property
    def ignored_dirs(self) -> frozenset[str]:
        """Return the immutable set of directory names skipped during traversal."""
        return self._ignored_dirs

    def validate_source(self, source: str) -> None:
        """Validate that ``source`` points to an existing, readable directory.

        Args:
            source: Filesystem path to the directory to audit.

        Raises:
            IngestionError: If the path is empty, missing, not a directory, or unreadable.
        """
        if not isinstance(source, str) or not source.strip():
            raise IngestionError(str(source), "Target path must be a non-empty string.")

        target = Path(source).expanduser()
        if not target.exists():
            raise IngestionError(source, "Target directory does not exist.")
        if not target.is_dir():
            raise IngestionError(source, "Target path must be a directory.")
        if not os.access(target, os.R_OK | os.X_OK):
            raise IngestionError(source, "Target directory is not readable.")

    def ingest(self, source: str) -> list[Path]:
        """Recursively collect all ``.py`` files beneath ``source``.

        Args:
            source: Filesystem path to the root directory.

        Returns:
            Sorted list of resolved ``Path`` objects for discovered ``.py`` files.

        Raises:
            IngestionError: If ``source`` fails validation or cannot be traversed.
        """
        self.validate_source(source)
        root = Path(source).expanduser().resolve()
        discovered: list[Path] = []

        try:
            for current_root, dir_names, file_names in os.walk(root):
                dir_names[:] = sorted(
                    directory
                    for directory in dir_names
                    if directory not in self._ignored_dirs
                )
                for file_name in sorted(file_names):
                    if file_name.endswith(".py"):
                        discovered.append((Path(current_root) / file_name).resolve())
        except OSError as exc:
            raise IngestionError(source, f"Filesystem traversal error: {exc}") from exc

        return sorted(discovered)
