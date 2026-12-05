"""Abstract base interface for codebase source ingestors."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class BaseIngestor(ABC):
    """Abstract base class defining the contract for Python source ingestion."""

    @abstractmethod
    def validate_source(self, source: str) -> None:
        """Validate that the provided source location is accessible and valid.

        Args:
            source: Path or identifier for the target Python codebase.

        Raises:
            IngestionError: If validation fails.
        """

    @abstractmethod
    def ingest(self, source: str) -> list[Path]:
        """Collect Python source file paths from the validated target.

        Args:
            source: Path or identifier for the target Python codebase.

        Returns:
            Sorted list of discovered ``.py`` file paths.

        Raises:
            IngestionError: If the source is invalid or unreadable.
        """
