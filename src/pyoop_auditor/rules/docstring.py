"""Docstring coverage audit rule for modules, classes, and public methods."""

from __future__ import annotations

from pyoop_auditor.models.metadata import MethodMetadata
from pyoop_auditor.models.project import CodebaseProject
from pyoop_auditor.models.score import CodebaseInsight, RuleFinding, RuleResult
from pyoop_auditor.rules.base import BaseAuditRule


class DocstringAuditor(BaseAuditRule):
    """Measures docstring coverage across modules, classes, and public callables."""

    def __init__(self, weight: float = 0.15) -> None:
        """Initialize the docstring auditor.

        Args:
            weight: Relative weight of this rule.
        """
        super().__init__(name="docstrings", category="Docstrings", weight=weight)

    def _build_callable_snippets(
        self, callable_meta: MethodMetadata, class_name: str | None = None
    ) -> tuple[str, str]:
        """Generate Before/After Google-style docstring snippets for a function or method."""
        indent = "    " if class_name is not None else ""
        params_sig = ", ".join(callable_meta.parameters)
        prefix = "async def" if callable_meta.is_async else "def"
        header = f"{indent}{prefix} {callable_meta.name}({params_sig}):"
        before = f"{header}\n{indent}    ..."

        arg_lines: list[str] = []
        eff_params = callable_meta.effective_parameters
        if eff_params:
            arg_lines.append(f"{indent}    Args:")
            for param in eff_params[:4]:
                arg_lines.append(f"{indent}        {param}: Description of {param}.")

        doc_body = [
            f'{indent}    """Summarize {callable_meta.name} behavior.',
        ]
        if arg_lines:
            doc_body.append("")
            doc_body.extend(arg_lines)
        doc_body.append(f'{indent}    """')
        after = "\n".join([header, *doc_body, f"{indent}    ..."])
        return before, after

    def evaluate(self, project: CodebaseProject) -> RuleResult:
        """Compute docstring coverage and flag undocumented public symbols.

        Args:
            project: Parsed ``CodebaseProject`` instance.

        Returns:
            ``RuleResult`` containing docstring coverage percentage, findings, and strengths.
        """
        if not project.modules:
            return RuleResult(
                rule_name=self.name,
                category=self.category,
                score=100.0,
                weight=self.weight,
                findings=(),
                metrics={"total_symbols": 0, "documented_symbols": 0, "coverage_percent": 100.0},
            )

        total_symbols = 0
        documented_symbols = 0
        pending_findings: list[tuple[str, int, str, str, str, str, str]] = []

        for module in project.modules:
            total_symbols += 1
            if module.has_docstring:
                documented_symbols += 1
            else:
                pending_findings.append(
                    (
                        module.file_path,
                        1,
                        "warning",
                        f"Module '{module.module_name}' is missing a module docstring.",
                        "Add a concise module-level docstring at the top of the file.",
                        "# module top without docstring",
                        f'"""Module {module.module_name} responsibilities and public API."""',
                    )
                )

            for func in module.functions:
                if not func.is_public:
                    continue
                total_symbols += 1
                if func.has_docstring:
                    documented_symbols += 1
                else:
                    before_code, after_code = self._build_callable_snippets(func)
                    pending_findings.append(
                        (
                            module.file_path,
                            func.line_number,
                            "info",
                            f"Public function '{func.name}' lacks a docstring.",
                            "Document arguments and return value using Google-style docstrings.",
                            before_code,
                            after_code,
                        )
                    )

            for cls in module.classes:
                total_symbols += 1
                if cls.has_docstring:
                    documented_symbols += 1
                else:
                    bases = f"({', '.join(cls.base_classes)})" if cls.base_classes else ""
                    pending_findings.append(
                        (
                            cls.file_path,
                            cls.line_number,
                            "warning",
                            f"Class '{cls.name}' is missing a class docstring.",
                            "Add a Google-style docstring summarizing class responsibilities.",
                            f"class {cls.name}{bases}:\n    ...",
                            (
                                f"class {cls.name}{bases}:\n"
                                f'    """Encapsulate {cls.name} responsibilities and state."""\n'
                                "    ..."
                            ),
                        )
                    )

                for method in cls.public_methods:
                    total_symbols += 1
                    if method.has_docstring:
                        documented_symbols += 1
                    else:
                        before_code, after_code = self._build_callable_snippets(
                            method, class_name=cls.name
                        )
                        pending_findings.append(
                            (
                                cls.file_path,
                                method.line_number,
                                "info",
                                f"Public method '{cls.name}.{method.name}' lacks a docstring.",
                                "Add a docstring describing behavior, parameters, and return values.",
                                before_code,
                                after_code,
                            )
                        )

        per_symbol_impact = (
            self.estimate_impact(100.0 / total_symbols) if total_symbols > 0 else 0.0
        )
        findings = [
            self.create_finding(
                file_path=fp,
                line_number=ln,
                severity=sev,
                message=msg,
                recommendation=rec,
                estimated_impact=per_symbol_impact,
                before_snippet=before_s,
                after_snippet=after_s,
            )
            for fp, ln, sev, msg, rec, before_s, after_s in pending_findings
        ]

        coverage = (documented_symbols / total_symbols * 100.0) if total_symbols > 0 else 100.0
        normalized = self.normalize_score(coverage)
        strengths: list[CodebaseInsight] = []
        if normalized >= 75.0 and total_symbols > 0:
            pct_str = f"{round(coverage)}%"
            strengths.append(
                self.create_insight(
                    title="Comprehensive API documentation",
                    detail=(
                        f"{documented_symbols} of {total_symbols} modules, classes, and public "
                        "callables include docstrings."
                    ),
                    metric_badge=f"{pct_str} coverage",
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
                "total_symbols": total_symbols,
                "documented_symbols": documented_symbols,
                "coverage_percent": round(coverage, 2),
            },
            strengths=tuple(strengths),
        )
