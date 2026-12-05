"""Source ingestion package for PyOOP-Auditor."""

from pyoop_auditor.ingestion.base import BaseIngestor
from pyoop_auditor.ingestion.local import LocalDirectoryIngestor

__all__ = ["BaseIngestor", "LocalDirectoryIngestor"]
