"""Abstract base rule definition and shared utilities for OOP auditors."""

from __future__ import annotations

import math
from abc import ABC, abstractmethod

from pyoop_auditor.exceptions import InvalidScoreError
from pyoop_auditor.models.project import CodebaseProject
from pyoop_auditor.models.score import CodebaseInsight, RuleFinding, RuleResult


class BaseAuditRule(ABC):
    """Abstract base class for all OOP static analysis audit rules."""

    def __init__(self, name: str, category: str, weight: float) -> None:
        """Initialize base audit rule attributes.

        Args:
            name: Unique identifier for the audit rule.
            category: OOP pillar name (e.g., ``"Encapsulation"``).
            weight: Relative contribution weight in ``(0.0, 1.0]``.

        Raises:
            InvalidScoreError: If ``weight`` is not a finite number in ``(0.0, 1.0]``.
        """
        if isinstance(weight, bool) or not isinstance(weight, (int, float)):
            raise InvalidScoreError(weight, "Rule weight must be numeric.")
        numeric_weight = float(weight)
        if not math.isfinite(numeric_weight) or numeric_weight <= 0.0 or numeric_weight > 1.0:
            raise InvalidScoreError(weight, "Rule weight must lie within (0.0, 1.0].")

        self._name = str(name)
        self._category = str(category)
        self._weight = numeric_weight

    @property
    def name(self) -> str:
        """Return the unique rule identifier."""
        return self._name

    @property
    def category(self) -> str:
        """Return the OOP pillar category."""
        return self._category

    @property
    def weight(self) -> float:
        """Return the rule's configured weight."""
        return self._weight

    @abstractmethod
    def evaluate(self, project: CodebaseProject) -> RuleResult:
        """Evaluate the rule against an analyzed codebase project.

        Args:
            project: Parsed ``CodebaseProject`` domain container.

        Returns:
            ``RuleResult`` containing the normalized score, findings, and strengths.
        """

    def normalize_score(self, raw: float) -> float:
        """Clamp a raw heuristic score into the inclusive ``[0.0, 100.0]`` range.

        Args:
            raw: Unbounded numeric score computed by a concrete rule.

        Returns:
            Clamped score rounded to two decimal places.
        """
        if not math.isfinite(raw):
            return 0.0
        clamped = max(0.0, min(100.0, float(raw)))
        return round(clamped, 2)

    def estimate_impact(self, rule_point_recovery: float) -> float:
        """Estimate overall OOP score gain from recovering points on this rule.

        Args:
            rule_point_recovery: Raw rule-level points recovered by resolving a finding.

        Returns:
            Weighted overall score impact in points, rounded to two decimal places.
        """
        if not math.isfinite(rule_point_recovery):
            return 0.0
        clamped = max(0.0, min(100.0, float(rule_point_recovery)))
        return round(clamped * self._weight, 2)

    def create_insight(
        self,
        title: str,
        detail: str,
        metric_badge: str,
        kind: str = "strength",
    ) -> CodebaseInsight:
        """Construct a standardized ``CodebaseInsight`` attributed to this rule.

        Args:
            title: Concise summary headline.
            detail: Concrete factual explanation grounded in AST metrics.
            metric_badge: Compact pill label (e.g., ``"95% protected"``).
            kind: Either ``"strength"`` or ``"weakness"``.

        Returns:
            Validated ``CodebaseInsight`` instance.
        """
        return CodebaseInsight(
            category=self._category,
            title=title,
            detail=detail,
            metric_badge=metric_badge,
            kind=kind,
        )

    def create_finding(
        self,
        file_path: str,
        line_number: int,
        severity: str,
        message: str,
        recommendation: str,
        estimated_impact: float = 0.0,
        before_snippet: str | None = None,
        after_snippet: str | None = None,
    ) -> RuleFinding:
        """Construct a standardized ``RuleFinding`` attributed to this rule.

        Args:
            file_path: Path to the offending source file.
            line_number: One-based source line number.
            severity: One of ``"info"``, ``"warning"``, or ``"error"``.
            message: Clear description of the detected issue.
            recommendation: Concrete refactoring guidance.
            estimated_impact: Estimated overall OOP score gain from fixing this issue.
            before_snippet: Optional AST-derived "before" code snippet.
            after_snippet: Optional AST-derived "after" refactored code snippet.

        Returns:
            Validated ``RuleFinding`` instance.
        """
        return RuleFinding(
            rule_name=self._name,
            file_path=file_path,
            line_number=max(1, int(line_number)),
            severity=severity,
            message=message,
            recommendation=recommendation,
            estimated_impact=estimated_impact,
            before_snippet=before_snippet,
            after_snippet=after_snippet,
        )
