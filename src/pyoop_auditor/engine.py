"""Polymorphic audit engine orchestrating ingestion, parsing, rules, and graphing."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pyoop_auditor.exceptions import PyOOPAuditorError, RuleEvaluationError
from pyoop_auditor.ingestion.base import BaseIngestor
from pyoop_auditor.ingestion.local import LocalDirectoryIngestor
from pyoop_auditor.models.project import CodebaseProject
from pyoop_auditor.models.score import AuditScore, CodebaseInsight, RuleFinding, RuleResult
from pyoop_auditor.parser.visitor import parse_project
from pyoop_auditor.reporting.graph_builder import GraphBuilder
from pyoop_auditor.rules.base import BaseAuditRule
from pyoop_auditor.rules.docstring import DocstringAuditor
from pyoop_auditor.rules.encapsulation import EncapsulationAuditor
from pyoop_auditor.rules.exceptions_rule import ExceptionHandlingAuditor
from pyoop_auditor.rules.inheritance import InheritanceDepthAuditor
from pyoop_auditor.rules.polymorphism import PolymorphismAuditor


class AuditEngine:
    """Orchestrates static OOP auditing by evaluating a polymorphic rule suite."""

    _SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}

    def __init__(
        self,
        rules: list[BaseAuditRule] | tuple[BaseAuditRule, ...] | None = None,
        ingestor: BaseIngestor | None = None,
        graph_builder: GraphBuilder | None = None,
    ) -> None:
        """Initialize the audit engine with configurable rules and collaborators.

        Args:
            rules: Optional sequence of ``BaseAuditRule`` instances. Defaults to
                the five core OOP rules with weights 25/25/20/15/15.
            ingestor: Optional source ingestor implementing ``BaseIngestor``.
            graph_builder: Optional ``GraphBuilder`` instance.

        Raises:
            ValueError: If an empty rule collection is provided.
            TypeError: If any rule does not inherit from ``BaseAuditRule``.
        """
        default_rules: tuple[BaseAuditRule, ...] = (
            EncapsulationAuditor(weight=0.25),
            PolymorphismAuditor(weight=0.25),
            InheritanceDepthAuditor(weight=0.20),
            DocstringAuditor(weight=0.15),
            ExceptionHandlingAuditor(weight=0.15),
        )
        selected_rules = tuple(rules) if rules is not None else default_rules
        if not selected_rules:
            raise ValueError("AuditEngine requires at least one BaseAuditRule.")
        for rule in selected_rules:
            if not isinstance(rule, BaseAuditRule):
                raise TypeError(
                    f"Expected BaseAuditRule instance, got {type(rule).__name__}."
                )

        self._rules: tuple[BaseAuditRule, ...] = selected_rules
        self._ingestor: BaseIngestor = (
            ingestor if ingestor is not None else LocalDirectoryIngestor()
        )
        self._graph_builder: GraphBuilder = (
            graph_builder if graph_builder is not None else GraphBuilder()
        )

    @property
    def rules(self) -> tuple[BaseAuditRule, ...]:
        """Return immutable tuple of configured audit rules."""
        return self._rules

    @property
    def ingestor(self) -> BaseIngestor:
        """Return the configured source ingestor."""
        return self._ingestor

    @property
    def graph_builder(self) -> GraphBuilder:
        """Return the configured architecture graph builder."""
        return self._graph_builder

    def _synthesize_weaknesses(self, results: list[RuleResult]) -> list[CodebaseInsight]:
        """Synthesize high-level architectural weaknesses from low-scoring rules and errors."""
        weaknesses: list[CodebaseInsight] = []
        sorted_results = sorted(results, key=lambda res: res.score)

        for result in sorted_results:
            error_findings = [f for f in result.findings if f.severity == "error"]
            if result.score < 70.0:
                lead = error_findings[0] if error_findings else (
                    result.findings[0] if result.findings else None
                )
                detail = (
                    lead.message
                    if lead is not None
                    else f"{result.category} scored {result.score:.1f}/100."
                )
                weaknesses.append(
                    CodebaseInsight(
                        category=result.category,
                        title=f"Low {result.category.lower()} adherence",
                        detail=detail,
                        metric_badge=f"{result.score:.1f}/100",
                        kind="weakness",
                    )
                )
            elif error_findings:
                weaknesses.append(
                    CodebaseInsight(
                        category=result.category,
                        title=f"High-severity {result.category.lower()} defect(s)",
                        detail=error_findings[0].message,
                        metric_badge=f"{len(error_findings)} error(s)",
                        kind="weakness",
                    )
                )

        return weaknesses

    def _rank_top_wins(
        self, results: list[RuleResult], overall_score: float, limit: int = 5
    ) -> tuple[list[RuleFinding], float]:
        """Select top highest-impact findings and compute capped potential score gain."""
        all_findings: list[RuleFinding] = [
            finding
            for result in results
            for finding in result.findings
            if finding.estimated_impact > 0.0
        ]
        ranked = sorted(
            all_findings,
            key=lambda item: (
                -item.estimated_impact,
                self._SEVERITY_ORDER.get(item.severity, 3),
                item.file_path,
                item.line_number,
            ),
        )
        top_wins = ranked[:limit]
        raw_gain = sum(item.estimated_impact for item in top_wins)
        capped_gain = round(min(max(0.0, 100.0 - overall_score), raw_gain), 2)
        return top_wins, capped_gain

    def evaluate(self, project: CodebaseProject) -> AuditScore:
        """Polymorphically evaluate all rules against ``project`` and aggregate score.

        Args:
            project: Populated ``CodebaseProject`` instance.

        Returns:
            Validated ``AuditScore`` containing weighted score, insights, and top wins.

        Raises:
            RuleEvaluationError: If any rule fails unexpectedly during evaluation.
        """
        results: list[RuleResult] = []
        raw_weights: dict[str, float] = {}

        for rule in self._rules:
            try:
                result = rule.evaluate(project)
            except PyOOPAuditorError:
                raise
            except (TypeError, ValueError, KeyError, AttributeError, ZeroDivisionError) as exc:
                raise RuleEvaluationError(rule.name, str(exc)) from exc

            results.append(result)
            raw_weights[rule.name] = rule.weight

        weight_sum = sum(raw_weights.values())
        normalized_weights = {
            name: weight / weight_sum for name, weight in raw_weights.items()
        }
        overall_score = round(
            sum(
                result.score * normalized_weights[result.rule_name]
                for result in results
            ),
            2,
        )

        strengths: list[CodebaseInsight] = [
            insight for result in results for insight in result.strengths
        ]
        weaknesses = self._synthesize_weaknesses(results)
        top_wins, potential_gain = self._rank_top_wins(results, overall_score)

        return AuditScore(
            overall_score=overall_score,
            rule_results=results,
            weights=normalized_weights,
            strengths=strengths,
            weaknesses=weaknesses,
            top_wins=top_wins,
            potential_score_gain=potential_gain,
        )

    def run_audit(self, source_path: str) -> dict[str, Any]:
        """Execute end-to-end ingestion, parsing, rule evaluation, and graph generation.

        Args:
            source_path: Filesystem path to the target Python directory.

        Returns:
            JSON-serializable report dictionary for API and CLI consumption.
        """
        files = self._ingestor.ingest(source_path)
        root_path = Path(source_path).expanduser().resolve()
        project = parse_project(root_path, files)
        score = self.evaluate(project)
        graph = self._graph_builder.build(project, findings=score.all_findings)

        score_dict = score.to_dict()
        parse_error_dicts = [err.to_dict() for err in project.parse_errors]

        return {
            "project": {
                "root_path": str(project.root_path),
                "total_files": project.total_files,
                "parsed_modules": len(project.modules),
                "parse_errors_count": len(project.parse_errors),
                "total_classes": len(project.all_classes),
            },
            "score": score_dict,
            "graph": graph,
            "parse_errors": parse_error_dicts,
            "summary": {
                "overall_score": score.overall_score,
                "grade": score.grade,
                "total_findings": len(score.all_findings),
                "potential_score_gain": score.potential_score_gain,
            },
        }
