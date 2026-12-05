"""Exception handling audit rule detecting bare excepts and swallowed errors."""

from __future__ import annotations

from pyoop_auditor.models.project import CodebaseProject
from pyoop_auditor.models.score import CodebaseInsight, RuleFinding, RuleResult
from pyoop_auditor.rules.base import BaseAuditRule


class ExceptionHandlingAuditor(BaseAuditRule):
    """Audits ``try/except`` handlers for bare excepts and silently swallowed exceptions."""

    def __init__(self, weight: float = 0.15) -> None:
        """Initialize the exception handling auditor.

        Args:
            weight: Relative weight of this rule.
        """
        super().__init__(
            name="exception_handling",
            category="Exception Handling",
            weight=weight,
        )

    def _build_handler_snippets(
        self, scope: str, before_clause: str, is_swallowed: bool
    ) -> tuple[str, str]:
        """Generate Before/After exception handling snippets."""
        body_line = "pass" if is_swallowed else "# broad catch"
        before = f"# In {scope}\ntry:\n    ...\n{before_clause}\n    {body_line}"
        after = (
            f"# In {scope}\n"
            "try:\n"
            "    ...\n"
            "except (ValueError, OSError) as exc:\n"
            '    raise DomainError(f"Operation failed: {exc}") from exc'
        )
        return before, after

    def evaluate(self, project: CodebaseProject) -> RuleResult:
        """Evaluate exception handling discipline across all modules in ``project``.

        Args:
            project: Parsed ``CodebaseProject`` instance.

        Returns:
            ``RuleResult`` with exception handling score, findings, and strengths.
        """
        handlers = [
            handler
            for module in project.modules
            for handler in module.exception_handlers
        ]
        if not handlers:
            return RuleResult(
                rule_name=self.name,
                category=self.category,
                score=100.0,
                weight=self.weight,
                findings=(),
                metrics={
                    "total_handlers": 0,
                    "bare_excepts": 0,
                    "swallowed_exceptions": 0,
                },
            )

        findings: list[RuleFinding] = []
        penalty = 0.0
        bare_count = 0
        swallowed_count = 0

        for handler in handlers:
            if handler.is_bare_except:
                bare_count += 1
                before_code, after_code = self._build_handler_snippets(
                    handler.enclosing_scope, "except:", handler.is_swallowed
                )
                findings.append(
                    self.create_finding(
                        file_path=handler.file_path,
                        line_number=handler.line_number,
                        severity="error",
                        message=(
                            f"Bare 'except:' clause in '{handler.enclosing_scope}' catches "
                            "SystemExit and KeyboardInterrupt."
                        ),
                        recommendation=(
                            "Catch specific exception classes (e.g., ValueError, OSError) "
                            "instead of using a bare except."
                        ),
                        estimated_impact=self.estimate_impact(25.0),
                        before_snippet=before_code,
                        after_snippet=after_code,
                    )
                )
                penalty += 25.0

            if handler.is_swallowed and not handler.has_reraise:
                swallowed_count += 1
                broad_types = {"Exception", "BaseException"}
                is_broad = handler.is_bare_except or bool(
                    broad_types.intersection(handler.exception_types)
                )
                exc_label = (
                    ", ".join(handler.exception_types) if handler.exception_types else ""
                )
                clause = f"except {exc_label}:" if exc_label else "except:"
                before_code, after_code = self._build_handler_snippets(
                    handler.enclosing_scope, clause, True
                )
                findings.append(
                    self.create_finding(
                        file_path=handler.file_path,
                        line_number=handler.line_number,
                        severity="error" if is_broad else "warning",
                        message=(
                            f"Exception silently swallowed with pass/... in "
                            f"'{handler.enclosing_scope}'."
                        ),
                        recommendation=(
                            "Log, recover explicitly, or wrap and re-raise a domain-specific "
                            "exception rather than silencing failures."
                        ),
                        estimated_impact=self.estimate_impact(20.0),
                        before_snippet=before_code,
                        after_snippet=after_code,
                    )
                )
                penalty += 20.0
            elif not handler.is_bare_except and not handler.has_reraise:
                if "BaseException" in handler.exception_types:
                    before_code, after_code = self._build_handler_snippets(
                        handler.enclosing_scope, "except BaseException as exc:", False
                    )
                    findings.append(
                        self.create_finding(
                            file_path=handler.file_path,
                            line_number=handler.line_number,
                            severity="warning",
                            message=(
                                f"Handler catches BaseException without re-raising in "
                                f"'{handler.enclosing_scope}'."
                            ),
                            recommendation=(
                                "Catch Exception or more specific subclasses rather than BaseException."
                            ),
                            estimated_impact=self.estimate_impact(15.0),
                            before_snippet=before_code,
                            after_snippet=after_code,
                        )
                    )
                    penalty += 15.0
                elif "Exception" in handler.exception_types:
                    before_code, after_code = self._build_handler_snippets(
                        handler.enclosing_scope, "except Exception as exc:", False
                    )
                    findings.append(
                        self.create_finding(
                            file_path=handler.file_path,
                            line_number=handler.line_number,
                            severity="info",
                            message=(
                                f"Overly broad 'except Exception' without re-raise in "
                                f"'{handler.enclosing_scope}'."
                            ),
                            recommendation=(
                                "Narrow the caught exception types to expected failure modes."
                            ),
                            estimated_impact=self.estimate_impact(5.0),
                            before_snippet=before_code,
                            after_snippet=after_code,
                        )
                    )
                    penalty += 5.0

        normalized = self.normalize_score(100.0 - penalty)
        strengths: list[CodebaseInsight] = []
        if normalized >= 75.0:
            strengths.append(
                self.create_insight(
                    title="Disciplined exception handling",
                    detail=(
                        f"All {len(handlers)} try/except block(s) catch targeted exceptions "
                        "without bare excepts or silently swallowed failures."
                    ),
                    metric_badge=f"{len(handlers)} handlers clean",
                    kind="strength",
                )
            )

        return RuleResult(
            rule_name=self.name,
            category=self.category,
            score=normalized,
            weight=self.weight,
            findings=tuple(findings),
            metrics={
                "total_handlers": len(handlers),
                "bare_excepts": bare_count,
                "swallowed_exceptions": swallowed_count,
            },
            strengths=tuple(strengths),
        )
