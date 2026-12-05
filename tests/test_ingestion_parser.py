"""Tests for local directory ingestion and static AST parsing."""

from __future__ import annotations

from pathlib import Path

import pytest

from pyoop_auditor.exceptions import IngestionError
from pyoop_auditor.ingestion import LocalDirectoryIngestor
from pyoop_auditor.parser import parse_project

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def test_ingestor_skips_ignored_directories(tmp_path: Path) -> None:
    """LocalDirectoryIngestor must prune virtualenvs and cache directories."""
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "core.py").write_text("class Core:\n    pass\n", encoding="utf-8")

    for ignored in (".venv", "__pycache__", "node_modules", ".git", "dist"):
        ignored_dir = tmp_path / ignored
        ignored_dir.mkdir()
        (ignored_dir / "ignored.py").write_text("x = 1\n", encoding="utf-8")

    ingestor = LocalDirectoryIngestor()
    files = ingestor.ingest(str(tmp_path))

    assert len(files) == 1
    assert files[0].name == "core.py"


def test_ingestor_raises_on_invalid_paths(tmp_path: Path) -> None:
    """LocalDirectoryIngestor must raise IngestionError for missing or file paths."""
    ingestor = LocalDirectoryIngestor()

    with pytest.raises(IngestionError):
        ingestor.ingest(str(tmp_path / "does_not_exist"))

    single_file = tmp_path / "single.py"
    single_file.write_text("pass\n", encoding="utf-8")
    with pytest.raises(IngestionError):
        ingestor.ingest(str(single_file))

    with pytest.raises(IngestionError):
        ingestor.ingest("   ")


def test_parse_project_handles_broken_syntax_gracefully() -> None:
    """Malformed .py files must produce ModuleParseError without aborting valid siblings."""
    broken_dir = FIXTURES_DIR / "broken_syntax"
    files = LocalDirectoryIngestor().ingest(str(broken_dir))

    project = parse_project(broken_dir, files)

    assert project.total_files == 2
    assert len(project.modules) == 1
    assert len(project.parse_errors) == 1
    assert project.modules[0].classes[0].name == "HealthyService"
    assert project.parse_errors[0].file_path.endswith("malformed.py")
    assert project.parse_errors[0].line_number is not None


def test_ast_parser_extracts_oop_metadata_accurately() -> None:
    """ASTCodebaseVisitor must capture bases, properties, visibilities, and docstrings."""
    clean_dir = FIXTURES_DIR / "clean_oop"
    files = LocalDirectoryIngestor().ingest(str(clean_dir))
    project = parse_project(clean_dir, files)

    by_name = {cls.name: cls for cls in project.all_classes}
    assert {"Shape", "Circle", "Rectangle", "ShapeRegistry"}.issubset(by_name.keys())

    shape_cls = by_name["Shape"]
    assert shape_cls.is_abstract is True
    assert "label" in shape_cls.property_names
    assert shape_cls.abstract_method_names == frozenset({"area", "scale"})

    circle_cls = by_name["Circle"]
    assert circle_cls.base_classes == ("Shape",)
    assert any(attr.name == "_radius" and attr.visibility == "protected" for attr in circle_cls.attributes)
