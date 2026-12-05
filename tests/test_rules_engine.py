"""Tests for individual OOP audit rules, AuditEngine, and GraphBuilder."""

from __future__ import annotations

from pathlib import Path

from pyoop_auditor.engine import AuditEngine

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def test_clean_oop_scores_above_80_and_strictly_higher_than_anti_pattern() -> None:
    """Clean OOP fixture must score > 80 and beat anti_pattern (< 55) decisively."""
    engine = AuditEngine()

    clean_report = engine.run_audit(str(FIXTURES_DIR / "clean_oop"))
    anti_report = engine.run_audit(str(FIXTURES_DIR / "anti_pattern"))

    clean_score = clean_report["score"]["overall_score"]
    anti_score = anti_report["score"]["overall_score"]

    assert clean_score > 80.0, f"Expected clean_oop > 80, got {clean_score}"
    assert anti_score < 55.0, f"Expected anti_pattern < 55, got {anti_score}"
    assert clean_score > anti_score


def test_anti_pattern_triggers_all_expected_rule_diagnostics() -> None:
    """Every OOP pillar must detect the planted defects in anti_pattern fixture."""
    engine = AuditEngine()
    report = engine.run_audit(str(FIXTURES_DIR / "anti_pattern"))
    results_by_name = {
        res["rule_name"]: res for res in report["score"]["rule_results"]
    }

    assert results_by_name["encapsulation"]["score"] < 40.0
    assert results_by_name["inheritance"]["metrics"]["max_depth"] >= 5
    assert results_by_name["inheritance"]["metrics"]["complex_multiple_inheritance_classes"] >= 1
    assert results_by_name["polymorphism"]["metrics"]["signature_mismatches"] >= 1
    assert results_by_name["polymorphism"]["metrics"]["missing_abstract_implementations"] >= 1
    assert results_by_name["docstrings"]["score"] < 30.0
    assert results_by_name["exception_handling"]["metrics"]["bare_excepts"] == 1
    assert results_by_name["exception_handling"]["metrics"]["swallowed_exceptions"] == 2


def test_graph_builder_generates_valid_mermaid_and_json() -> None:
    """GraphBuilder must output valid Mermaid classDiagram and nodes/edges JSON."""
    engine = AuditEngine()
    report = engine.run_audit(str(FIXTURES_DIR / "clean_oop"))

    mermaid = report["graph"]["mermaid"]
    assert mermaid.startswith("classDiagram")
    assert "class Shape {" in mermaid
    assert "<<abstract>>" in mermaid
    assert "Shape <|-- Circle" in mermaid
    assert "Shape <|-- Rectangle" in mermaid

    nodes = report["graph"]["nodes"]
    edges = report["graph"]["edges"]
    assert len(nodes) >= 4
    assert any(edge["source"].endswith("Shape") and edge["target"].endswith("Circle") for edge in edges)


def test_encapsulation_auditor_does_not_flag_property_setter_assignments(tmp_path: Path) -> None:
    """Calling self.prop = value in __init__ when @prop.setter exists must not be flagged."""
    sample = tmp_path / "validated_model.py"
    sample.write_text(
        '"""Validated model module."""\n\n\n'
        "class ValidatedAccount:\n"
        '    """Account with property-validated initialization."""\n\n'
        "    def __init__(self, balance: float) -> None:\n"
        '        """Initialize account."""\n'
        "        self._balance: float = 0.0\n"
        "        self.balance = balance\n\n"
        "    @property\n"
        "    def balance(self) -> float:\n"
        '        """Return current balance."""\n'
        "        return self._balance\n\n"
        "    @balance.setter\n"
        "    def balance(self, value: float) -> None:\n"
        '        """Set validated balance."""\n'
        "        self._balance = value\n",
        encoding="utf-8",
    )

    engine = AuditEngine()
    report = engine.run_audit(str(tmp_path))
    encap = next(
        res for res in report["score"]["rule_results"] if res["rule_name"] == "encapsulation"
    )
    assert encap["score"] == 100.0
    assert encap["findings_count"] == 0


def test_clean_oop_emits_strengths_and_anti_pattern_emits_weaknesses_wins_and_snippets() -> None:
    """Clean OOP must yield strengths; anti_pattern must yield weaknesses, ranked top_wins, and snippets."""
    engine = AuditEngine()

    clean_report = engine.run_audit(str(FIXTURES_DIR / "clean_oop"))
    clean_score = clean_report["score"]
    assert len(clean_score["strengths"]) >= 3
    assert all(item["kind"] == "strength" for item in clean_score["strengths"])
    assert clean_score["weaknesses"] == []

    anti_report = engine.run_audit(str(FIXTURES_DIR / "anti_pattern"))
    anti_score = anti_report["score"]
    assert len(anti_score["weaknesses"]) >= 3
    assert all(item["kind"] == "weakness" for item in anti_score["weaknesses"])

    top_wins = anti_score["top_wins"]
    assert 1 <= len(top_wins) <= 5
    impacts = [item["estimated_impact"] for item in top_wins]
    assert all(val > 0.0 for val in impacts)
    assert impacts == sorted(impacts, reverse=True)
    assert anti_score["potential_score_gain"] > 0.0

    for finding in anti_score["findings"]:
        assert finding["before_snippet"]
        assert finding["after_snippet"]
