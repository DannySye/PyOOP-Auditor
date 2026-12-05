"""Unit tests for encapsulated domain models and custom exceptions."""

from __future__ import annotations

from pathlib import Path

import pytest

from pyoop_auditor.exceptions import InvalidScoreError, ModuleParseError
from pyoop_auditor.models import (
    AttributeMetadata,
    AuditScore,
    ClassMetadata,
    CodebaseInsight,
    CodebaseProject,
    MethodMetadata,
    ParsedModule,
    RuleFinding,
    RuleResult,
)


def test_audit_score_validates_bounds_and_rejects_invalid_values() -> None:
    """AuditScore must enforce [0.0, 100.0] bounds and positive finite weights."""
    result = RuleResult(
        rule_name="encapsulation",
        category="Encapsulation",
        score=92.5,
        weight=0.25,
    )
    score = AuditScore(
        overall_score=92.5,
        rule_results=[result],
        weights={"encapsulation": 1.0},
    )
    assert score.overall_score == 92.5
    assert score.grade == "A"
    assert score.to_dict()["grade"] == "A"

    with pytest.raises(InvalidScoreError):
        score.overall_score = -0.1

    with pytest.raises(InvalidScoreError):
        score.overall_score = 100.01

    with pytest.raises(InvalidScoreError):
        score.overall_score = float("nan")

    with pytest.raises(InvalidScoreError):
        score.overall_score = True  # type: ignore[assignment]

    with pytest.raises(InvalidScoreError):
        score.weights = {"encapsulation": 0.0}

    with pytest.raises(InvalidScoreError):
        RuleResult(
            rule_name="bad",
            category="Encapsulation",
            score=150.0,
            weight=0.5,
        )


def test_codebase_project_encapsulation_and_defensive_copies(tmp_path: Path) -> None:
    """CodebaseProject must protect internal lists via immutable tuple views."""
    project = CodebaseProject(tmp_path)
    assert project.modules == ()
    assert project.parse_errors == ()

    method = MethodMetadata(
        name="compute",
        parameters=("self", "x"),
        decorators=("abstractmethod",),
        has_docstring=True,
        line_number=10,
    )
    attr = AttributeMetadata(name="_value", visibility="protected", line_number=5)
    cls = ClassMetadata(
        name="Sample",
        module_name="sample",
        file_path=str(tmp_path / "sample.py"),
        line_number=3,
        base_classes=("ABC",),
        methods=(method,),
        attributes=(attr,),
        has_docstring=True,
    )
    module = ParsedModule(
        file_path=str(tmp_path / "sample.py"),
        module_name="sample",
        has_docstring=True,
        classes=(cls,),
        line_count=20,
    )

    project.add_module(module)
    project.record_parse_error(ModuleParseError("broken.py", 4, "invalid syntax"))

    assert len(project.modules) == 1
    assert len(project.all_classes) == 1
    assert project.total_files == 2
    assert cls.is_abstract is True

    with pytest.raises(TypeError):
        project.add_module("not-a-module")  # type: ignore[arg-type]

    with pytest.raises(TypeError):
        project.record_parse_error("not-an-error")  # type: ignore[arg-type]


def test_rule_finding_validation() -> None:
    """RuleFinding must validate severity, line numbers, and estimated_impact."""
    finding = RuleFinding(
        rule_name="docstrings",
        file_path="app.py",
        line_number=12,
        severity="warning",
        message="Missing docstring",
        recommendation="Add docstring",
        estimated_impact=2.5,
        before_snippet="class Foo:\n    ...",
        after_snippet='class Foo:\n    """Doc."""\n    ...',
    )
    finding_dict = finding.to_dict()
    assert finding_dict["severity"] == "warning"
    assert finding_dict["estimated_impact"] == 2.5
    assert finding_dict["before_snippet"] is not None
    assert finding_dict["after_snippet"] is not None

    with pytest.raises(ValueError):
        RuleFinding(
            rule_name="docstrings",
            file_path="app.py",
            line_number=1,
            severity="critical",
            message="Bad",
            recommendation="Fix",
        )

    with pytest.raises(InvalidScoreError):
        RuleFinding(
            rule_name="docstrings",
            file_path="app.py",
            line_number=1,
            severity="warning",
            message="Bad impact",
            recommendation="Fix",
            estimated_impact=-1.0,
        )


def test_codebase_insight_and_audit_score_extended_fields() -> None:
    """CodebaseInsight and AuditScore must validate and serialize strengths, weaknesses, and top_wins."""
    strength = CodebaseInsight(
        category="Encapsulation",
        title="Strong state encapsulation",
        detail="95% protected attributes",
        metric_badge="95% protected",
        kind="strength",
    )
    weakness = CodebaseInsight(
        category="Docstrings",
        title="Low docstrings adherence",
        detail="Missing docstrings",
        metric_badge="45.0/100",
        kind="weakness",
    )
    win = RuleFinding(
        rule_name="docstrings",
        file_path="mod.py",
        line_number=1,
        severity="warning",
        message="Missing docstring",
        recommendation="Add docstring",
        estimated_impact=8.0,
    )
    result = RuleResult(
        rule_name="encapsulation",
        category="Encapsulation",
        score=95.0,
        weight=0.25,
        strengths=(strength,),
    )
    score = AuditScore(
        overall_score=95.0,
        rule_results=[result],
        weights={"encapsulation": 1.0},
        strengths=[strength],
        weaknesses=[weakness],
        top_wins=[win],
        potential_score_gain=8.0,
    )

    # Capped at 100.0 - 95.0 = 5.0
    assert score.potential_score_gain == 5.0
    assert len(score.strengths) == 1
    assert len(score.weaknesses) == 1
    assert len(score.top_wins) == 1

    serialized = score.to_dict()
    assert serialized["strengths"][0]["metric_badge"] == "95% protected"
    assert serialized["weaknesses"][0]["kind"] == "weakness"
    assert serialized["top_wins"][0]["estimated_impact"] == 8.0
    assert serialized["potential_score_gain"] == 5.0

    with pytest.raises(ValueError):
        CodebaseInsight(
            category="Encapsulation",
            title="Invalid",
            detail="Bad kind",
            metric_badge="0",
            kind="neutral",
        )
