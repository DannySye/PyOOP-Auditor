"""PyOOP-Auditor: Static OOP analysis and architecture visualization toolkit."""

from pyoop_auditor.engine import AuditEngine
from pyoop_auditor.exceptions import (
    IngestionError,
    InvalidScoreError,
    ModuleParseError,
    PyOOPAuditorError,
    RuleEvaluationError,
)
from pyoop_auditor.models.score import CodebaseInsight

__version__ = "1.0.0"

__all__ = [
    "AuditEngine",
    "CodebaseInsight",
    "IngestionError",
    "InvalidScoreError",
    "ModuleParseError",
    "PyOOPAuditorError",
    "RuleEvaluationError",
    "__version__",
]
