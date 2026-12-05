"""Encapsulation audit rule inspecting attribute visibility and property accessors."""

from __future__ import annotations

from pyoop_auditor.models.metadata import AttributeMetadata, ClassMetadata
from pyoop_auditor.models.project import CodebaseProject
from pyoop_auditor.models.score import CodebaseInsight, RuleFinding, RuleResult
from pyoop_auditor.rules.base import BaseAuditRule


class EncapsulationAuditor(BaseAuditRule):
    """Evaluates encapsulation discipline across class instance attributes.

    Rewards classes that keep ``self._attr`` / ``self.__attr`` private or
    protected and expose controlled ``@property`` accessors, while penalizing
    excessive exposed public mutable ``self.attr`` state.
    """

    def __init__(self, weight: float = 0.25) -> None:
        """Initialize the encapsulation auditor.

        Args:
            weight: Relative rule weight in the aggregate score.
        """
        super().__init__(name="encapsulation", category="Encapsulation", weight=weight)

    def _build_class_snippets(
        self, cls: ClassMetadata, public_attrs: list[AttributeMetadata]
    ) -> tuple[str, str]:
        """Generate Before/After property encapsulation snippets for a class."""
        preview_attrs = public_attrs[:3]
        before_lines = [f"class {cls.name}:", "    def __init__(self) -> None:"]
        for attr in preview_attrs:
            before_lines.append(f"        self.{attr.name} = ...")

        first = preview_attrs[0].name
        after_lines = [f"class {cls.name}:", "    def __init__(self) -> None:"]
        for attr in preview_attrs:
            after_lines.append(f"        self._{attr.name} = ...")
        after_lines.extend(
            [
                "",
                "    @property",
                f"    def {first}(self):",
                f'        """Return validated {first}."""',
                f"        return self._{first}",
                "",
                f"    @{first}.setter",
                f"    def {first}(self, value) -> None:",
                f"        self._{first} = value",
            ]
        )
        return "\n".join(before_lines), "\n".join(after_lines)

    def _build_attr_snippets(
        self, cls: ClassMetadata, attr: AttributeMetadata
    ) -> tuple[str, str]:
        """Generate Before/After encapsulation snippets for a single public attribute."""
        before = (
            f"class {cls.name}:\n"
            f"    def __init__(self, {attr.name}) -> None:\n"
            f"        self.{attr.name} = {attr.name}"
        )
        after = (
            f"class {cls.name}:\n"
            f"    def __init__(self, {attr.name}) -> None:\n"
            f"        self._{attr.name} = {attr.name}\n\n"
            f"    @property\n"
            f"    def {attr.name}(self):\n"
            f'        """Return {attr.name}."""\n'
            f"        return self._{attr.name}\n\n"
            f"    @{attr.name}.setter\n"
            f"    def {attr.name}(self, value) -> None:\n"
            f"        self._{attr.name} = value"
        )
        return before, after

    def evaluate(self, project: CodebaseProject) -> RuleResult:
        """Evaluate attribute encapsulation across all classes in ``project``.

        Args:
            project: Parsed ``CodebaseProject`` instance.

        Returns:
            ``RuleResult`` with encapsulation score, findings, strengths, and metrics.
        """
        classes = project.all_classes
        if not classes:
            return RuleResult(
                rule_name=self.name,
                category=self.category,
                score=100.0,
                weight=self.weight,
                findings=(),
                metrics={"total_classes": 0, "total_instance_attributes": 0},
            )

        per_class_attrs: list[
            tuple[ClassMetadata, list[AttributeMetadata], list[AttributeMetadata], list[AttributeMetadata]]
        ] = []
        total_instance_attrs = 0
        protected_or_private = 0
        public_attrs_total = 0
        property_backed_count = 0

        for cls in classes:
            setter_names = cls.property_setter_names
            instance_attrs = [
                attr
                for attr in cls.attributes
                if not attr.is_class_attribute
                and not (attr.visibility == "public" and attr.name in setter_names)
            ]
            public_attrs = [attr for attr in instance_attrs if attr.visibility == "public"]
            hidden_attrs = [attr for attr in instance_attrs if attr.visibility != "public"]

            total_instance_attrs += len(instance_attrs)
            protected_or_private += len(hidden_attrs)
            public_attrs_total += len(public_attrs)

            prop_names = cls.property_names
            for attr in hidden_attrs:
                if attr.logical_name in prop_names or attr.name in prop_names:
                    property_backed_count += 1

            per_class_attrs.append((cls, instance_attrs, public_attrs, hidden_attrs))

        findings: list[RuleFinding] = []
        penalty = 0.0

        for cls, _, public_attrs, _ in per_class_attrs:
            if len(public_attrs) >= 4:
                names_preview = ", ".join(attr.name for attr in public_attrs[:5])
                class_penalty = min(25.0, len(public_attrs) * 4.0)
                ratio_gain = (
                    (len(public_attrs) / total_instance_attrs) * 90.0
                    if total_instance_attrs > 0
                    else 0.0
                )
                before_code, after_code = self._build_class_snippets(cls, public_attrs)
                findings.append(
                    self.create_finding(
                        file_path=cls.file_path,
                        line_number=cls.line_number,
                        severity="error",
                        message=(
                            f"Class '{cls.name}' exposes {len(public_attrs)} public mutable "
                            f"instance attributes ({names_preview})."
                        ),
                        recommendation=(
                            "Prefix internal state with '_' or '__' and expose controlled "
                            "@property getters/setters with validation."
                        ),
                        estimated_impact=self.estimate_impact(class_penalty + ratio_gain),
                        before_snippet=before_code,
                        after_snippet=after_code,
                    )
                )
                penalty += class_penalty
            elif public_attrs:
                ratio_per_attr = (90.0 / total_instance_attrs) if total_instance_attrs > 0 else 0.0
                for attr in public_attrs:
                    before_code, after_code = self._build_attr_snippets(cls, attr)
                    findings.append(
                        self.create_finding(
                            file_path=cls.file_path,
                            line_number=attr.line_number,
                            severity="warning",
                            message=(
                                f"Class '{cls.name}' exposes public instance attribute "
                                f"'self.{attr.name}'."
                            ),
                            recommendation=(
                                f"Convert 'self.{attr.name}' to 'self._{attr.name}' and "
                                "provide a @property accessor if external read access is needed."
                            ),
                            estimated_impact=self.estimate_impact(3.0 + ratio_per_attr),
                            before_snippet=before_code,
                            after_snippet=after_code,
                        )
                    )
                penalty += len(public_attrs) * 3.0

        if total_instance_attrs == 0:
            raw_score = 100.0
            encap_ratio = 1.0
            backing_ratio = 1.0
        else:
            encap_ratio = protected_or_private / total_instance_attrs
            backing_ratio = (
                property_backed_count / protected_or_private
                if protected_or_private > 0
                else 0.0
            )
            base_score = encap_ratio * 90.0
            property_bonus = min(10.0, backing_ratio * 20.0) if protected_or_private > 0 else 0.0
            raw_score = base_score + property_bonus - penalty

        normalized = self.normalize_score(raw_score)
        strengths: list[CodebaseInsight] = []
        if normalized >= 75.0 and total_instance_attrs > 0:
            pct_protected = round(encap_ratio * 100)
            strengths.append(
                self.create_insight(
                    title="Strong state encapsulation",
                    detail=(
                        f"{pct_protected}% of instance attributes ({protected_or_private}/"
                        f"{total_instance_attrs}) use protected or private naming, with "
                        f"{property_backed_count} backed by @property accessors."
                    ),
                    metric_badge=f"{pct_protected}% protected",
                    kind="strength",
                )
            )
        elif normalized >= 75.0 and classes:
            strengths.append(
                self.create_insight(
                    title="Zero exposed mutable instance state",
                    detail=(
                        f"All {len(classes)} classes avoid exposing raw public instance attributes."
                    ),
                    metric_badge="0 public attrs",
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
                "total_instance_attributes": total_instance_attrs,
                "protected_or_private_attributes": protected_or_private,
                "public_attributes": public_attrs_total,
                "property_backed_attributes": property_backed_count,
                "encapsulation_ratio": round(encap_ratio, 3),
                "property_backing_ratio": round(backing_ratio, 3),
            },
            strengths=tuple(strengths),
        )
