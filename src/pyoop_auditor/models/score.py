"""Validated scoring, insight, and diagnostic finding domain models."""

from __future__ import annotations

import math
from typing import Any

from pyoop_auditor.exceptions import InvalidScoreError


def _validate_score(value: float | int) -> float:
    """Validate that a numeric score lies within ``[0.0, 100.0]``.

    Args:
        value: Candidate numeric score.

    Returns:
        Validated float score rounded to two decimal places.

    Raises:
        InvalidScoreError: If the score is boolean, non-numeric, non-finite, or out of bounds.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidScoreError(value, "Score must be an int or float (not bool).")
    numeric = float(value)
    if not math.isfinite(numeric):
        raise InvalidScoreError(value, "Score must be a finite number.")
    if numeric < 0.0 or numeric > 100.0:
        raise InvalidScoreError(value, "Score must be within [0.0, 100.0].")
    return round(numeric, 2)


def _validate_weight(value: float | int) -> float:
    """Validate that a rule weight is finite and within ``(0.0, 1.0]``.

    Args:
        value: Candidate rule weight.

    Returns:
        Validated float weight.

    Raises:
        InvalidScoreError: If the weight is boolean, non-numeric, non-finite, or out of bounds.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidScoreError(value, "Weight must be an int or float (not bool).")
    numeric = float(value)
    if not math.isfinite(numeric):
        raise InvalidScoreError(value, "Weight must be a finite number.")
    if numeric <= 0.0 or numeric > 1.0:
        raise InvalidScoreError(value, "Weight must be in (0.0, 1.0].")
    return numeric


def _validate_non_negative_float(value: float | int) -> float:
    """Validate that a numeric impact or score gain is finite and ``>= 0.0``.

    Args:
        value: Candidate numeric impact or gain value.

    Returns:
        Validated float rounded to two decimal places.

    Raises:
        InvalidScoreError: If the value is boolean, non-numeric, non-finite, or negative.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidScoreError(value, "Impact value must be an int or float (not bool).")
    numeric = float(value)
    if not math.isfinite(numeric):
        raise InvalidScoreError(value, "Impact value must be finite.")
    if numeric < 0.0:
        raise InvalidScoreError(value, "Impact value must be >= 0.0.")
    return round(numeric, 2)


class CodebaseInsight:
    """Represents a positive strength or structural weakness summarized for a codebase."""

    _VALID_KINDS = frozenset({"strength", "weakness"})

    def __init__(
        self,
        category: str,
        title: str,
        detail: str,
        metric_badge: str,
        kind: str = "strength",
    ) -> None:
        """Initialize an architectural insight summary item.

        Args:
            category: OOP pillar or subsystem category (e.g., ``"Encapsulation"``).
            title: Short headline summarizing the strength or weakness.
            detail: Concrete factual explanation grounded in AST metrics.
            metric_badge: Compact pill label (e.g., ``"92% protected"`` or ``"Depth 5"``).
            kind: Either ``"strength"`` or ``"weakness"``.

        Raises:
            ValueError: If ``kind`` is not ``"strength"`` or ``"weakness"``.
        """
        if kind not in self._VALID_KINDS:
            raise ValueError(
                f"Invalid insight kind '{kind}'; expected one of {sorted(self._VALID_KINDS)}."
            )
        self._category = str(category)
        self._title = str(title)
        self._detail = str(detail)
        self._metric_badge = str(metric_badge)
        self._kind = kind

    @property
    def category(self) -> str:
        """Return the OOP pillar category."""
        return self._category

    @property
    def title(self) -> str:
        """Return the insight headline."""
        return self._title

    @property
    def detail(self) -> str:
        """Return the detailed explanation."""
        return self._detail

    @property
    def metric_badge(self) -> str:
        """Return the compact metric badge text."""
        return self._metric_badge

    @property
    def kind(self) -> str:
        """Return ``'strength'`` or ``'weakness'``."""
        return self._kind

    def to_dict(self) -> dict[str, Any]:
        """Serialize the insight into a JSON-compatible dictionary.

        Returns:
            Dictionary containing category, title, detail, metric_badge, and kind.
        """
        return {
            "category": self._category,
            "title": self._title,
            "detail": self._detail,
            "metric_badge": self._metric_badge,
            "kind": self._kind,
        }


class RuleFinding:
    """Represents a single diagnostic finding produced by an audit rule."""

    _VALID_SEVERITIES = frozenset({"info", "warning", "error"})

    def __init__(
        self,
        rule_name: str,
        file_path: str,
        line_number: int,
        severity: str,
        message: str,
        recommendation: str,
        estimated_impact: float = 0.0,
        before_snippet: str | None = None,
        after_snippet: str | None = None,
    ) -> None:
        """Initialize a diagnostic rule finding.

        Args:
            rule_name: Name of the rule emitting the finding.
            file_path: File path associated with the finding.
            line_number: One-based line number associated with the finding.
            severity: Severity level (``"info"``, ``"warning"``, or ``"error"``).
            message: Clear summary of the detected OOP issue.
            recommendation: Actionable refactoring guidance.
            estimated_impact: Estimated overall OOP score recovery in points (>= 0.0).
            before_snippet: Optional AST-derived "before" code example.
            after_snippet: Optional AST-derived refactored "after" code example.

        Raises:
            ValueError: If severity is unsupported or line_number < 1.
            InvalidScoreError: If ``estimated_impact`` is negative or non-numeric.
        """
        if severity not in self._VALID_SEVERITIES:
            raise ValueError(
                f"Invalid severity '{severity}'; expected one of {sorted(self._VALID_SEVERITIES)}."
            )
        if line_number < 1:
            raise ValueError("line_number must be >= 1.")
        self._rule_name = str(rule_name)
        self._file_path = str(file_path)
        self._line_number = int(line_number)
        self._severity = severity
        self._message = str(message)
        self._recommendation = str(recommendation)
        self._estimated_impact = _validate_non_negative_float(estimated_impact)
        self._before_snippet = str(before_snippet) if before_snippet is not None else None
        self._after_snippet = str(after_snippet) if after_snippet is not None else None

    @property
    def rule_name(self) -> str:
        """Return the rule name that emitted this finding."""
        return self._rule_name

    @property
    def file_path(self) -> str:
        """Return the file path associated with this finding."""
        return self._file_path

    @property
    def line_number(self) -> int:
        """Return the one-based line number associated with this finding."""
        return self._line_number

    @property
    def severity(self) -> str:
        """Return the finding severity (info, warning, or error)."""
        return self._severity

    @property
    def message(self) -> str:
        """Return the diagnostic message."""
        return self._message

    @property
    def recommendation(self) -> str:
        """Return the refactoring recommendation."""
        return self._recommendation

    @property
    def estimated_impact(self) -> float:
        """Return estimated overall OOP score gain from fixing this finding."""
        return self._estimated_impact

    @property
    def before_snippet(self) -> str | None:
        """Return the optional before-refactoring code snippet."""
        return self._before_snippet

    @property
    def after_snippet(self) -> str | None:
        """Return the optional after-refactoring code snippet."""
        return self._after_snippet

    def to_dict(self) -> dict[str, Any]:
        """Serialize the finding to a JSON-compatible dictionary.

        Returns:
            Dictionary representation of the finding including impact and snippets.
        """
        return {
            "rule_name": self._rule_name,
            "file_path": self._file_path,
            "line_number": self._line_number,
            "severity": self._severity,
            "message": self._message,
            "recommendation": self._recommendation,
            "estimated_impact": self._estimated_impact,
            "before_snippet": self._before_snippet,
            "after_snippet": self._after_snippet,
        }


class RuleResult:
    """Encapsulates the evaluated score, weight, findings, and strengths of a rule."""

    def __init__(
        self,
        rule_name: str,
        category: str,
        score: float,
        weight: float,
        findings: tuple[RuleFinding, ...] | list[RuleFinding] = (),
        metrics: dict[str, Any] | None = None,
        strengths: tuple[CodebaseInsight, ...] | list[CodebaseInsight] = (),
    ) -> None:
        """Initialize a rule evaluation result.

        Args:
            rule_name: Unique name of the rule.
            category: OOP pillar category (e.g., ``"Encapsulation"``).
            score: Validated score within ``[0.0, 100.0]``.
            weight: Validated weight within ``(0.0, 1.0]``.
            findings: Diagnostic findings generated by the rule.
            metrics: Optional supplementary metrics dictionary.
            strengths: Positive ``CodebaseInsight`` highlights emitted by the rule.

        Raises:
            InvalidScoreError: If ``score`` or ``weight`` is out of bounds.
            TypeError: If ``strengths`` contains non-``CodebaseInsight`` entries.
        """
        validated_strengths: list[CodebaseInsight] = []
        for item in strengths:
            if not isinstance(item, CodebaseInsight):
                raise TypeError(
                    f"Expected CodebaseInsight in strengths, got {type(item).__name__}."
                )
            validated_strengths.append(item)

        self._rule_name = str(rule_name)
        self._category = str(category)
        self._score = _validate_score(score)
        self._weight = _validate_weight(weight)
        self._findings = tuple(findings)
        self._metrics = dict(metrics) if metrics is not None else {}
        self._strengths = tuple(validated_strengths)

    @property
    def rule_name(self) -> str:
        """Return the rule name."""
        return self._rule_name

    @property
    def category(self) -> str:
        """Return the OOP pillar category name."""
        return self._category

    @property
    def score(self) -> float:
        """Return the validated rule score in [0.0, 100.0]."""
        return self._score

    @score.setter
    def score(self, value: float) -> None:
        """Set and validate the rule score within [0.0, 100.0]."""
        self._score = _validate_score(value)

    @property
    def weight(self) -> float:
        """Return the rule weight."""
        return self._weight

    @weight.setter
    def weight(self, value: float) -> None:
        """Set and validate the rule weight within (0.0, 1.0]."""
        self._weight = _validate_weight(value)

    @property
    def findings(self) -> tuple[RuleFinding, ...]:
        """Return an immutable tuple of rule findings."""
        return self._findings

    @property
    def metrics(self) -> dict[str, Any]:
        """Return a shallow copy of supplementary metrics."""
        return dict(self._metrics)

    @property
    def strengths(self) -> tuple[CodebaseInsight, ...]:
        """Return an immutable tuple of positive insights emitted by this rule."""
        return self._strengths

    def to_dict(self) -> dict[str, Any]:
        """Serialize the rule result to a JSON-compatible dictionary.

        Returns:
            Dictionary representation of the rule result.
        """
        return {
            "rule_name": self._rule_name,
            "category": self._category,
            "score": self._score,
            "weight": self._weight,
            "findings_count": len(self._findings),
            "findings": [finding.to_dict() for finding in self._findings],
            "metrics": dict(self._metrics),
            "strengths": [item.to_dict() for item in self._strengths],
        }


class AuditScore:
    """Encapsulates the aggregate weighted audit score, insights, and top refactoring wins.

    Internal state (``_overall_score``, ``_rule_results``, ``_weights``,
    ``_strengths``, ``_weaknesses``, ``_top_wins``, ``_potential_score_gain``)
    is kept private and protected by validated ``@property`` accessors.
    """

    def __init__(
        self,
        overall_score: float,
        rule_results: list[RuleResult] | tuple[RuleResult, ...],
        weights: dict[str, float],
        strengths: list[CodebaseInsight] | tuple[CodebaseInsight, ...] = (),
        weaknesses: list[CodebaseInsight] | tuple[CodebaseInsight, ...] = (),
        top_wins: list[RuleFinding] | tuple[RuleFinding, ...] = (),
        potential_score_gain: float = 0.0,
    ) -> None:
        """Initialize an aggregate audit score.

        Args:
            overall_score: Weighted overall score in ``[0.0, 100.0]``.
            rule_results: Individual ``RuleResult`` entries.
            weights: Mapping of rule name to normalized positive weight.
            strengths: Executive-level "What's Good" insights.
            weaknesses: Executive-level "What's Bad" architectural liabilities.
            top_wins: Top ranked ``RuleFinding`` items ordered by estimated impact.
            potential_score_gain: Estimated total gain from resolving ``top_wins``.

        Raises:
            InvalidScoreError: If ``overall_score``, weights, or gain violate bounds.
            TypeError: If collections contain unexpected item types.
        """
        self._overall_score: float = 0.0
        self._rule_results: list[RuleResult] = []
        self._weights: dict[str, float] = {}

        self.overall_score = overall_score
        self.rule_results = list(rule_results)
        self.weights = weights

        validated_strengths: list[CodebaseInsight] = []
        for item in strengths:
            if not isinstance(item, CodebaseInsight):
                raise TypeError(f"Expected CodebaseInsight, got {type(item).__name__}.")
            validated_strengths.append(item)

        validated_weaknesses: list[CodebaseInsight] = []
        for item in weaknesses:
            if not isinstance(item, CodebaseInsight):
                raise TypeError(f"Expected CodebaseInsight, got {type(item).__name__}.")
            validated_weaknesses.append(item)

        validated_wins: list[RuleFinding] = []
        for finding in top_wins:
            if not isinstance(finding, RuleFinding):
                raise TypeError(f"Expected RuleFinding, got {type(finding).__name__}.")
            validated_wins.append(finding)

        validated_gain = _validate_non_negative_float(potential_score_gain)
        max_possible_gain = round(max(0.0, 100.0 - self._overall_score), 2)

        self._strengths: tuple[CodebaseInsight, ...] = tuple(validated_strengths)
        self._weaknesses: tuple[CodebaseInsight, ...] = tuple(validated_weaknesses)
        self._top_wins: tuple[RuleFinding, ...] = tuple(validated_wins)
        self._potential_score_gain: float = min(validated_gain, max_possible_gain)

    @property
    def overall_score(self) -> float:
        """Return the validated overall score in [0.0, 100.0]."""
        return self._overall_score

    @overall_score.setter
    def overall_score(self, value: float) -> None:
        """Set and validate the overall score within [0.0, 100.0]."""
        self._overall_score = _validate_score(value)

    @property
    def rule_results(self) -> tuple[RuleResult, ...]:
        """Return an immutable tuple of individual rule results."""
        return tuple(self._rule_results)

    @rule_results.setter
    def rule_results(self, results: list[RuleResult] | tuple[RuleResult, ...]) -> None:
        """Validate and store the rule result list."""
        validated: list[RuleResult] = []
        for item in results:
            if not isinstance(item, RuleResult):
                raise TypeError(f"Expected RuleResult, got {type(item).__name__}.")
            validated.append(item)
        self._rule_results = validated

    @property
    def weights(self) -> dict[str, float]:
        """Return a defensive copy of the rule weight mapping."""
        return dict(self._weights)

    @weights.setter
    def weights(self, value: dict[str, float]) -> None:
        """Validate and store the rule weight mapping."""
        if not isinstance(value, dict) or not value:
            raise InvalidScoreError(value, "Weights must be a non-empty dictionary.")
        validated: dict[str, float] = {}
        for key, weight in value.items():
            validated[str(key)] = _validate_weight(weight)
        self._weights = validated

    @property
    def strengths(self) -> tuple[CodebaseInsight, ...]:
        """Return immutable tuple of positive codebase strengths."""
        return self._strengths

    @property
    def weaknesses(self) -> tuple[CodebaseInsight, ...]:
        """Return immutable tuple of key architectural weaknesses."""
        return self._weaknesses

    @property
    def top_wins(self) -> tuple[RuleFinding, ...]:
        """Return immutable tuple of highest-impact refactoring findings."""
        return self._top_wins

    @property
    def potential_score_gain(self) -> float:
        """Return capped estimated score gain from addressing ``top_wins``."""
        return self._potential_score_gain

    @property
    def grade(self) -> str:
        """Return letter grade corresponding to the overall score."""
        if self._overall_score >= 90.0:
            return "A"
        if self._overall_score >= 80.0:
            return "B"
        if self._overall_score >= 70.0:
            return "C"
        if self._overall_score >= 60.0:
            return "D"
        return "F"

    @property
    def all_findings(self) -> tuple[RuleFinding, ...]:
        """Return all diagnostic findings aggregated across every rule."""
        findings: list[RuleFinding] = []
        for result in self._rule_results:
            findings.extend(result.findings)
        return tuple(findings)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the aggregate audit score for API and CLI output.

        Returns:
            Dictionary containing overall_score, grade, weights, rule_results,
            findings, strengths, weaknesses, top_wins, and potential_score_gain.
        """
        return {
            "overall_score": self._overall_score,
            "grade": self.grade,
            "weights": dict(self._weights),
            "rule_results": [result.to_dict() for result in self._rule_results],
            "findings": [finding.to_dict() for finding in self.all_findings],
            "strengths": [item.to_dict() for item in self._strengths],
            "weaknesses": [item.to_dict() for item in self._weaknesses],
            "top_wins": [finding.to_dict() for finding in self._top_wins],
            "potential_score_gain": self._potential_score_gain,
        }
