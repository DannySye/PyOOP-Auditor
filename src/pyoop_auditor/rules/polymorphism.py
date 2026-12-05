"""Polymorphism audit rule checking ABC contracts and override signature consistency."""

from __future__ import annotations

from pyoop_auditor.models.metadata import ClassMetadata, MethodMetadata
from pyoop_auditor.models.project import CodebaseProject
from pyoop_auditor.models.score import CodebaseInsight, RuleFinding, RuleResult
from pyoop_auditor.rules.base import BaseAuditRule


class PolymorphismAuditor(BaseAuditRule):
    """Evaluates abstract base contracts, abstract method fulfillment, and override safety."""

    _SKIPPED_OVERRIDE_METHODS = frozenset({"__init__", "__new__", "__repr__", "__str__"})

    def __init__(self, weight: float = 0.25) -> None:
        """Initialize the polymorphism auditor.

        Args:
            weight: Relative weight of this rule.
        """
        super().__init__(name="polymorphism", category="Polymorphism", weight=weight)

    def _build_class_lookup(self, classes: tuple[ClassMetadata, ...]) -> dict[str, ClassMetadata]:
        """Build lookup map from class name and module-qualified name to metadata."""
        lookup: dict[str, ClassMetadata] = {}
        for cls in classes:
            lookup.setdefault(cls.name, cls)
            if cls.module_name:
                lookup[f"{cls.module_name}.{cls.name}"] = cls
        return lookup

    def _resolve_parent(
        self, base_name: str, lookup: dict[str, ClassMetadata]
    ) -> ClassMetadata | None:
        """Resolve a base class name to a parsed project class if available."""
        if base_name in lookup:
            return lookup[base_name]
        return lookup.get(base_name.rsplit(".", maxsplit=1)[-1])

    def _collect_ancestors(
        self,
        cls: ClassMetadata,
        lookup: dict[str, ClassMetadata],
    ) -> list[ClassMetadata]:
        """Collect all reachable project ancestor classes in breadth-first order."""
        ancestors: list[ClassMetadata] = []
        seen: set[str] = {f"{cls.module_name}.{cls.name}"}
        queue: list[ClassMetadata] = [cls]

        while queue:
            current = queue.pop(0)
            for base_name in current.base_classes:
                parent = self._resolve_parent(base_name, lookup)
                if parent is None:
                    continue
                parent_key = f"{parent.module_name}.{parent.name}"
                if parent_key not in seen:
                    seen.add(parent_key)
                    ancestors.append(parent)
                    queue.append(parent)

        return ancestors

    def _format_signature(self, cls: ClassMetadata, method: MethodMetadata) -> str:
        """Format a readable Python method definition line from metadata."""
        params = list(method.parameters)
        if method.has_varargs:
            params.append("*args")
        if method.has_kwargs:
            params.append("**kwargs")
        decorator_lines: list[str] = []
        if method.is_staticmethod:
            decorator_lines.append("    @staticmethod")
        elif method.is_classmethod:
            decorator_lines.append("    @classmethod")
        prefix = "async def" if method.is_async else "def"
        sig_line = f"    {prefix} {method.name}({', '.join(params)}):"
        body = "\n".join([f"class {cls.name}:", *decorator_lines, sig_line, "        ..."])
        return body

    def _check_override_compatibility(
        self,
        child_cls: ClassMetadata,
        child_method: MethodMetadata,
        parent_cls: ClassMetadata,
        parent_method: MethodMetadata,
    ) -> tuple[RuleFinding | None, float]:
        """Verify that an overridden method preserves Liskov-compatible call signatures."""
        before_code = self._format_signature(child_cls, child_method)
        after_code = self._format_signature(child_cls, parent_method)

        if child_method.is_staticmethod != parent_method.is_staticmethod:
            return (
                self.create_finding(
                    file_path=child_cls.file_path,
                    line_number=child_method.line_number,
                    severity="warning",
                    message=(
                        f"Override '{child_cls.name}.{child_method.name}' changes "
                        f"@staticmethod binding from '{parent_cls.name}'."
                    ),
                    recommendation=(
                        "Keep method binding (@staticmethod/@classmethod/instance) "
                        "consistent with the overridden parent method."
                    ),
                    estimated_impact=self.estimate_impact(10.0),
                    before_snippet=before_code,
                    after_snippet=after_code,
                ),
                10.0,
            )

        if child_method.is_classmethod != parent_method.is_classmethod:
            return (
                self.create_finding(
                    file_path=child_cls.file_path,
                    line_number=child_method.line_number,
                    severity="warning",
                    message=(
                        f"Override '{child_cls.name}.{child_method.name}' changes "
                        f"@classmethod binding from '{parent_cls.name}'."
                    ),
                    recommendation=(
                        "Keep method binding (@classmethod/instance) consistent across overrides."
                    ),
                    estimated_impact=self.estimate_impact(10.0),
                    before_snippet=before_code,
                    after_snippet=after_code,
                ),
                10.0,
            )

        parent_min = parent_method.min_positional_args
        parent_max = parent_method.max_positional_args
        child_min = child_method.min_positional_args
        child_max = child_method.max_positional_args

        if parent_max is not None and child_min > parent_max:
            return (
                self.create_finding(
                    file_path=child_cls.file_path,
                    line_number=child_method.line_number,
                    severity="error",
                    message=(
                        f"Signature mismatch on '{child_cls.name}.{child_method.name}': "
                        f"requires at least {child_min} arguments, while "
                        f"'{parent_cls.name}.{parent_method.name}' accepts at most {parent_max}."
                    ),
                    recommendation=(
                        "Align overridden method parameters with the base contract or make "
                        "extra child parameters optional with defaults."
                    ),
                    estimated_impact=self.estimate_impact(15.0),
                    before_snippet=before_code,
                    after_snippet=after_code,
                ),
                15.0,
            )

        if child_max is not None and child_max < len(parent_method.effective_parameters):
            return (
                self.create_finding(
                    file_path=child_cls.file_path,
                    line_number=child_method.line_number,
                    severity="error",
                    message=(
                        f"Signature mismatch on '{child_cls.name}.{child_method.name}': "
                        f"accepts at most {child_max} positional args, breaking "
                        f"'{parent_cls.name}.{parent_method.name}' ({len(parent_method.effective_parameters)} expected)."
                    ),
                    recommendation=(
                        "Preserve all base class positional parameters (or accept *args) so "
                        "polymorphic callers can invoke the override interchangeably."
                    ),
                    estimated_impact=self.estimate_impact(15.0),
                    before_snippet=before_code,
                    after_snippet=after_code,
                ),
                15.0,
            )

        if child_max is not None and child_max < parent_min:
            return (
                self.create_finding(
                    file_path=child_cls.file_path,
                    line_number=child_method.line_number,
                    severity="error",
                    message=(
                        f"Signature mismatch on '{child_cls.name}.{child_method.name}': "
                        f"incompatible minimum argument count with '{parent_cls.name}'."
                    ),
                    recommendation="Match the parent method's parameter arity.",
                    estimated_impact=self.estimate_impact(15.0),
                    before_snippet=before_code,
                    after_snippet=after_code,
                ),
                15.0,
            )

        return None, 0.0

    def evaluate(self, project: CodebaseProject) -> RuleResult:
        """Evaluate ABC interface adoption, fulfillment, and override consistency.

        Args:
            project: Parsed ``CodebaseProject`` instance.

        Returns:
            ``RuleResult`` with polymorphism score, findings, strengths, and metrics.
        """
        classes = project.all_classes
        if not classes:
            return RuleResult(
                rule_name=self.name,
                category=self.category,
                score=100.0,
                weight=self.weight,
                findings=(),
                metrics={"total_classes": 0, "abstract_classes": 0, "overrides_checked": 0},
            )

        lookup = self._build_class_lookup(classes)
        abstract_classes = [cls for cls in classes if cls.is_abstract]
        findings: list[RuleFinding] = []
        penalty = 0.0
        overrides_checked = 0
        signature_mismatches = 0
        missing_abstract_impls = 0

        if len(classes) >= 2 and not abstract_classes:
            first_cls = classes[0]
            first_method = first_cls.public_methods[0].name if first_cls.public_methods else "execute"
            before_abc = f"class {first_cls.name}:\n    def {first_method}(self):\n        ..."
            after_abc = (
                "from abc import ABC, abstractmethod\n\n"
                f"class Base{first_cls.name}(ABC):\n"
                "    @abstractmethod\n"
                f"    def {first_method}(self):\n"
                '        """Define polymorphic contract."""\n\n'
                f"class {first_cls.name}(Base{first_cls.name}):\n"
                f"    def {first_method}(self):\n"
                "        ..."
            )
            findings.append(
                self.create_finding(
                    file_path=first_cls.file_path,
                    line_number=first_cls.line_number,
                    severity="warning",
                    message=(
                        "No ABC or @abstractmethod polymorphic contracts found across "
                        f"{len(classes)} classes."
                    ),
                    recommendation=(
                        "Introduce shared abc.ABC base classes with @abstractmethod hooks "
                        "where multiple components share a behavioral contract."
                    ),
                    estimated_impact=self.estimate_impact(30.0),
                    before_snippet=before_abc,
                    after_snippet=after_abc,
                )
            )
            penalty += 30.0

        for cls in classes:
            ancestors = self._collect_ancestors(cls, lookup)
            if not ancestors:
                continue

            if not cls.is_abstract:
                implemented_methods = {
                    method.name for method in cls.methods if not method.is_abstractmethod
                }
                for ancestor in ancestors:
                    if not ancestor.is_abstract:
                        implemented_methods.update(
                            m.name for m in ancestor.methods if not m.is_abstractmethod
                        )

                required_abstract_map: dict[str, MethodMetadata] = {}
                for ancestor in ancestors:
                    for method in ancestor.methods:
                        if method.is_abstractmethod:
                            required_abstract_map.setdefault(method.name, method)

                for missing in sorted(set(required_abstract_map.keys()) - implemented_methods):
                    missing_abstract_impls += 1
                    abstract_meta = required_abstract_map[missing]
                    params_str = ", ".join(abstract_meta.parameters or ("self",))
                    bases_str = ", ".join(cls.base_classes)
                    before_missing = f"class {cls.name}({bases_str}):\n    # '{missing}' is not implemented"
                    after_missing = (
                        f"class {cls.name}({bases_str}):\n"
                        f"    def {missing}({params_str}):\n"
                        f'        """Implement {missing} contract."""\n'
                        f"        ..."
                    )
                    findings.append(
                        self.create_finding(
                            file_path=cls.file_path,
                            line_number=cls.line_number,
                            severity="error",
                            message=(
                                f"Concrete class '{cls.name}' does not implement inherited "
                                f"@abstractmethod '{missing}'."
                            ),
                            recommendation=(
                                f"Implement '{missing}' on '{cls.name}' with a compatible "
                                "method signature."
                            ),
                            estimated_impact=self.estimate_impact(15.0),
                            before_snippet=before_missing,
                            after_snippet=after_missing,
                        )
                    )
                    penalty += 15.0

            checked_names: set[str] = set()
            for ancestor in ancestors:
                for child_method in cls.methods:
                    if (
                        child_method.name in self._SKIPPED_OVERRIDE_METHODS
                        or child_method.name in checked_names
                    ):
                        continue
                    parent_method = ancestor.get_method(child_method.name)
                    if parent_method is None:
                        continue
                    checked_names.add(child_method.name)
                    overrides_checked += 1
                    finding, cost = self._check_override_compatibility(
                        cls, child_method, ancestor, parent_method
                    )
                    if finding is not None:
                        signature_mismatches += 1
                        findings.append(finding)
                        penalty += cost

        normalized = self.normalize_score(100.0 - penalty)
        strengths: list[CodebaseInsight] = []
        if normalized >= 75.0 and abstract_classes:
            strengths.append(
                self.create_insight(
                    title="Clean polymorphic ABC contracts",
                    detail=(
                        f"{len(abstract_classes)} abstract base class(es) define clear "
                        f"interfaces with {overrides_checked} verified compatible override(s)."
                    ),
                    metric_badge=f"{len(abstract_classes)} ABCs",
                    kind="strength",
                )
            )
        elif normalized >= 75.0:
            strengths.append(
                self.create_insight(
                    title="Consistent method overrides",
                    detail=(
                        f"Checked {overrides_checked} method override(s) with zero signature "
                        "mismatches."
                    ),
                    metric_badge=f"{overrides_checked} overrides OK",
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
                "total_classes": len(classes),
                "abstract_classes": len(abstract_classes),
                "overrides_checked": overrides_checked,
                "signature_mismatches": signature_mismatches,
                "missing_abstract_implementations": missing_abstract_impls,
            },
            strengths=tuple(strengths),
        )
