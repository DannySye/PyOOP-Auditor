"""Domain models package for PyOOP-Auditor."""

from pyoop_auditor.models.metadata import (
    AttributeMetadata,
    ClassMetadata,
    ExceptionHandlerMetadata,
    MethodMetadata,
    ParsedModule,
)
from pyoop_auditor.models.project import CodebaseProject
from pyoop_auditor.models.score import AuditScore, CodebaseInsight, RuleFinding, RuleResult

__all__ = [
    "AttributeMetadata",
    "AuditScore",
    "ClassMetadata",
    "CodebaseInsight",
    "CodebaseProject",
    "ExceptionHandlerMetadata",
    "MethodMetadata",
    "ParsedModule",
    "RuleFinding",
    "RuleResult",
]
