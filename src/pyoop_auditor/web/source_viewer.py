"""Safe source-code line and context reader for diagnostic findings."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pyoop_auditor.exceptions import IngestionError


class SourceContextReader:
    """Reads exact Python source lines and surrounding context for audit findings."""

    def __init__(self, default_context: int = 5, max_lines: int = 2000) -> None:
        """Initialize the source context reader.

        Args:
            default_context: Number of lines before and after the target line.
            max_lines: Maximum number of lines returned when ``full_file=True``.

        Raises:
            ValueError: If ``default_context`` is negative or ``max_lines < 1``.
        """
        if default_context < 0:
            raise ValueError("default_context must be >= 0.")
        if max_lines < 1:
            raise ValueError("max_lines must be >= 1.")
        self._default_context: int = int(default_context)
        self._max_lines: int = int(max_lines)

    @property
    def default_context(self) -> int:
        """Return the default number of surrounding context lines."""
        return self._default_context

    @property
    def max_lines(self) -> int:
        """Return the maximum number of lines returned in full-file view."""
        return self._max_lines

    def read_context(
        self,
        file_path: str,
        line_number: int = 1,
        context: int | None = None,
        root_path: str | None = None,
        full_file: bool = False,
    ) -> dict[str, Any]:
        """Read the exact target line and surrounding lines from a Python source file.

        Args:
            file_path: Filesystem path to the ``.py`` file.
            line_number: One-based line number of the finding.
            context: Optional override for surrounding context lines (clamped to ``[0, 50]``).
            root_path: Optional audited root directory used to enforce containment.
            full_file: When True, return up to ``max_lines`` starting from line 1.

        Returns:
            Dictionary with ``file_path``, ``relative_path``, ``file_name``,
            ``target_line``, ``total_lines``, ``start_line``, ``end_line``,
            ``truncated``, ``exact_line_code``, and ``lines``.

        Raises:
            IngestionError: If the file is missing, non-Python, outside ``root_path``,
                or cannot be read.
        """
        if not file_path or not file_path.strip():
            raise IngestionError("", "File path must not be empty.")

        target = Path(file_path.strip()).expanduser().resolve()
        if not target.exists():
            raise IngestionError(str(target), "Source file does not exist.")
        if not target.is_file():
            raise IngestionError(str(target), "Source path is not a regular file.")
        if target.suffix.lower() != ".py":
            raise IngestionError(str(target), "Only Python (.py) source files can be inspected.")

        relative_path = target.name
        if root_path and root_path.strip():
            root = Path(root_path.strip()).expanduser().resolve()
            if not target.is_relative_to(root):
                raise IngestionError(
                    str(target),
                    "File path is outside the audited project root.",
                )
            relative_path = str(target.relative_to(root))

        try:
            text = target.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            raise IngestionError(str(target), f"Unable to read source file: {exc}") from exc

        all_lines = text.splitlines()
        total_lines = len(all_lines)
        if total_lines == 0:
            return {
                "file_path": str(target),
                "relative_path": relative_path,
                "file_name": target.name,
                "target_line": 1,
                "total_lines": 0,
                "start_line": 1,
                "end_line": 0,
                "truncated": False,
                "exact_line_code": "",
                "lines": [],
            }

        target_line = max(1, min(int(line_number), total_lines))
        ctx = max(
            0,
            min(50, self._default_context if context is None else int(context)),
        )
        start_line = 1 if full_file else max(1, target_line - ctx)
        end_line = (
            min(total_lines, self._max_lines)
            if full_file
            else min(total_lines, target_line + ctx)
        )

        lines = [
            {
                "line_number": ln,
                "content": all_lines[ln - 1],
                "is_target": ln == target_line,
            }
            for ln in range(start_line, end_line + 1)
        ]

        return {
            "file_path": str(target),
            "relative_path": relative_path,
            "file_name": target.name,
            "target_line": target_line,
            "total_lines": total_lines,
            "start_line": start_line,
            "end_line": end_line,
            "truncated": bool(full_file and total_lines > self._max_lines),
            "exact_line_code": all_lines[target_line - 1],
            "lines": lines,
        }
