"""Inheritance depth and hierarchy complexity audit rule."""

from __future__ import annotations

from pyoop_auditor.models.metadata import ClassMetadata
from pyoop_auditor.models.project import CodebaseProject
from pyoop_auditor.models.score import CodebaseInsight, RuleFinding, RuleResult
from pyoop_auditor.rules.base import BaseAuditRule


class InheritanceDepthAuditor(BaseAuditRule):
    """Analyzes class inheritance depth and non-abstract multiple inheritance."""

    _MAX_RECOMMENDED_DEPTH = 3
    _INTERFACE_BASE_NAMES = frozenset(
        {"ABC", "ABCMeta", "Protocol", "Generic", "Exception", "object"}
    )

    def __init__(self, weight: float = 0.20, max_depth: int = _MAX_RECOMMENDED_DEPTH) -> None:
        """Initialize the inheritance depth auditor.

        Args:
            weight: Relative weight of this rule.
            max_depth: Maximum acceptable inheritance depth before flagging.
        """
        super().__init__(name="inheritance", category="Inheritance", weight=weight)
        self._max_depth = max(1, int(max_depth))

    def _build_class_lookup(self, classes: tuple[ClassMetadata, ...]) -> dict[str, ClassMetadata]:
        """Build lookup map from simple and qualified class names to metadata."""
        lookup: dict[str, ClassMetadata] = {}
        for cls in classes:
            lookup.setdefault(cls.name, cls)
            if cls.module_name:
                lookup[f"{cls.module_name}.{cls.name}"] = cls
        return lookup

    def _resolve_parent(
        self, base_name: str, lookup: dict[str, ClassMetadata]
    ) -> ClassMetadata | None:
        """Resolve a base expression string to a project ``ClassMetadata`` if present."""
        if base_name in lookup:
            return lookup[base_name]
        short_name = base_name.rsplit(".", maxsplit=1)[-1]
        return lookup.get(short_name)

    def _compute_depth(
        self,
        cls: ClassMetadata,
        lookup: dict[str, ClassMetadata],
        visiting: set[str],
        cache: dict[str, int],
    ) -> tuple[int, bool]:
        """Compute inheritance depth for ``cls`` with cycle detection."""
        cache_key = f"{cls.module_name}.{cls.name}:{cls.line_number}"
        if cache_key in cache:
            return cache[cache_key], False
        if cache_key in visiting:
            return 0, True

        visiting.add(cache_key)
        max_parent_depth = 0
        cycle_detected = False

        for base_name in cls.base_classes:
            short_name = base_name.rsplit(".", maxsplit=1)[-1]
            if short_name == "object":
                continue
            parent_cls = self._resolve_parent(base_name, lookup)
            if parent_cls is None:
                max_parent_depth = max(max_parent_depth, 1)
            else:
                parent_depth, has_cycle = self._compute_depth(
                    parent_cls, lookup, visiting, cache
                )
                if has_cycle:
                    cycle_detected = True
                max_parent_depth = max(max_parent_depth, 1 + parent_depth)

        visiting.remove(cache_key)
        cache[cache_key] = max_parent_depth
        return max_parent_depth, cycle_detected

    def _is_interface_or_mixin(
        self, base_name: str, lookup: dict[str, ClassMetadata]
    ) -> bool:
        """Return True if a base class represents an abstract contract, protocol, or mixin."""
        short_name = base_name.rsplit(".", maxsplit=1)[-1]
        if short_name in self._INTERFACE_BASE_NAMES:
            return True
        if short_name.endswith(("Mixin", "Interface", "Protocol")):
            return True
        parent_cls = self._resolve_parent(base_name, lookup)
        return parent_cls is not None and parent_cls.is_abstract

    def _build_composition_snippets(
        self, cls: ClassMetadata, bases: tuple[str, ...]
    ) -> tuple[str, str]:
        """Generate Before/After composition refactoring snippets for deep/multi inheritance."""
        bases_str = ", ".join(bases) if bases else "BaseClass"
        primary_base = bases[0].rsplit(".", maxsplit=1)[-1] if bases else "Collaborator"
        before = f"class {cls.name}({bases_str}):\n    ..."
        collaborators = [b.rsplit(".", maxsplit=1)[-1] for b in bases]
        params = ", ".join(f"{b.lower()}: {b}" for b in collaborators[:3])
        assigns = "\n".join(f"        self._{b.lower()} = {b.lower()}" for b in collaborators[:3])
        after = (
            f"class {cls.name}:  # Inject {primary_base} via composition\n"
            f"    def __init__(self, {params}) -> None:\n"
            f"{assigns}"
        )
        return before, after

    def evaluate(self, project: CodebaseProject) -> RuleResult:
        """Evaluate inheritance depth and multiple-inheritance complexity.

        Args:
            project: Parsed ``CodebaseProject`` instance.

        Returns:
            ``RuleResult`` with inheritance score, findings, strengths, and depth metrics.
        """
        classes = project.all_classes
        if not classes:
            return RuleResult(
                rule_name=self.name,
                category=self.category,
                score=100.0,
                weight=self.weight,
                findings=(),
                metrics={"total_classes": 0, "max_depth": 0},
            )

        lookup = self._build_class_lookup(classes)
        cache: dict[str, int] = {}
        findings: list[RuleFinding] = []
        penalty = 0.0
        max_depth_seen = 0
        deep_classes = 0
        complex_mi_classes = 0

        for cls in classes:
            depth, has_cycle = self._compute_depth(cls, lookup, set(), cache)
            max_depth_seen = max(max_depth_seen, depth)

            if has_cycle:
                before_code, after_code = self._build_composition_snippets(cls, cls.base_classes)
                findings.append(
                    self.create_finding(
                        file_path=cls.file_path,
                        line_number=cls.line_number,
                        severity="error",
                        message=f"Cyclic inheritance detected involving class '{cls.name}'.",
                        recommendation="Break the inheritance cycle via composition or an abstract base.",
                        estimated_impact=self.estimate_impact(25.0),
                        before_snippet=before_code,
                        after_snippet=after_code,
                    )
                )
                penalty += 25.0

            if depth > self._max_depth:
                deep_classes += 1
                excess = depth - self._max_depth
                rule_cost = 15.0 * excess
                before_code, after_code = self._build_composition_snippets(cls, cls.base_classes)
                findings.append(
                    self.create_finding(
                        file_path=cls.file_path,
                        line_number=cls.line_number,
                        severity="error" if depth >= self._max_depth + 2 else "warning",
                        message=(
                            f"Class '{cls.name}' has inheritance depth {depth}, "
                            f"exceeding recommended maximum of {self._max_depth}."
                        ),
                        recommendation=(
                            "Prefer shallow hierarchies combined with composition over deep "
                            "multi-level inheritance chains."
                        ),
                        estimated_impact=self.estimate_impact(rule_cost),
                        before_snippet=before_code,
                        after_snippet=after_code,
                    )
                )
                penalty += rule_cost

            concrete_bases = [
                base
                for base in cls.base_classes
                if not self._is_interface_or_mixin(base, lookup)
            ]
            if len(concrete_bases) > 1:
                complex_mi_classes += 1
                before_code, after_code = self._build_composition_snippets(
                    cls, tuple(concrete_bases)
                )
                findings.append(
                    self.create_finding(
                        file_path=cls.file_path,
                        line_number=cls.line_number,
                        severity="warning",
                        message=(
                            f"Class '{cls.name}' uses complex non-ABC multiple inheritance "
                            f"({', '.join(concrete_bases)})."
                        ),
                        recommendation=(
                            "Replace multiple concrete base classes with a single base class "
                            "plus ABC interfaces or composition."
                        ),
                        estimated_impact=self.estimate_impact(15.0),
                        before_snippet=before_code,
                        after_snippet=after_code,
                    )
                )
                penalty += 15.0

        normalized = self.normalize_score(100.0 - penalty)
        strengths: list[CodebaseInsight] = []
        if normalized >= 75.0:
            strengths.append(
                self.create_insight(
                    title="Shallow, maintainable inheritance hierarchy",
                    detail=(
                        f"Maximum inheritance depth across {len(classes)} classes is "
                        f"{max_depth_seen} (within recommended limit of {self._max_depth}), "
                        "avoiding fragile deep hierarchies."
                    ),
                    metric_badge=f"Max depth {max_depth_seen}",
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
                "max_depth": max_depth_seen,
                "deep_hierarchy_classes": deep_classes,
                "complex_multiple_inheritance_classes": complex_mi_classes,
            },
            strengths=tuple(strengths),
        )
