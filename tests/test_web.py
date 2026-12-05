"""Integration tests for the FastAPI web dashboard and REST endpoints."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from pyoop_auditor.web.app import create_app
from pyoop_auditor.web.directory_picker import DirectoryPickerService

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def test_dashboard_html_uses_local_tailwind_bundle_without_cdn() -> None:
    """GET / must render HTML referencing local bundles and never external CDNs."""
    client = TestClient(create_app())
    response = client.get("/")

    assert response.status_code == 200
    assert "cdn.tailwindcss.com" not in response.text
    assert "cdn." not in response.text
    assert "jsdelivr" not in response.text
    assert "/static/css/output.css" in response.text
    assert "/static/vendor/chart.umd.min.js" in response.text
    assert "/static/vendor/mermaid.min.js" in response.text
    assert "/static/vendor/cytoscape.min.js" in response.text
    assert "/static/js/class_graph.js" in response.text
    assert "PyOOP-Auditor" in response.text
    assert "What's Good" in response.text
    assert "What's Bad" in response.text
    assert "Top Refactoring Wins" in response.text
    assert "home-browse-folder-btn" in response.text
    assert "header-browse-folder-btn" in response.text
    assert "folder-browser-modal" in response.text
    assert "theme-toggle-btn" in response.text
    assert "pyoop_auditor_theme" in response.text
    assert "arch-fullscreen-btn" in response.text
    assert "toggle-inspector-btn" in response.text


def test_static_compiled_css_is_served_and_non_empty() -> None:
    """GET /static/css/output.css and /static/vendor/*.js must return non-empty local bundles."""
    client = TestClient(create_app())
    response = client.get("/static/css/output.css")

    assert response.status_code == 200
    assert len(response.text.strip()) > 100

    for vendor_asset in (
        "/static/vendor/chart.umd.min.js",
        "/static/vendor/mermaid.min.js",
        "/static/vendor/dagre.min.js",
        "/static/vendor/cytoscape.min.js",
        "/static/vendor/cytoscape-dagre.js",
        "/static/js/class_graph.js",
    ):
        asset_resp = client.get(vendor_asset)
        assert asset_resp.status_code == 200, f"Missing vendor bundle: {vendor_asset}"
        assert len(asset_resp.text.strip()) > 100


def test_post_api_audit_valid_and_broken_syntax_and_invalid_path(tmp_path: Path) -> None:
    """POST /api/audit must return structured reports and HTTP 400 for invalid paths."""
    client = TestClient(create_app())

    clean_resp = client.post(
        "/api/audit",
        json={"project_path": str(FIXTURES_DIR / "clean_oop")},
    )
    assert clean_resp.status_code == 200
    clean_data = clean_resp.json()
    assert clean_data["score"]["overall_score"] > 80.0
    assert clean_data["graph"]["mermaid"].startswith("classDiagram")
    assert len(clean_data["score"]["strengths"]) >= 1
    assert "weaknesses" in clean_data["score"]
    assert "top_wins" in clean_data["score"]
    assert "potential_score_gain" in clean_data["score"]

    anti_resp = client.post(
        "/api/audit",
        json={"project_path": str(FIXTURES_DIR / "anti_pattern")},
    )
    assert anti_resp.status_code == 200
    anti_data = anti_resp.json()
    assert len(anti_data["score"]["weaknesses"]) >= 1
    assert len(anti_data["score"]["top_wins"]) >= 1
    assert anti_data["score"]["potential_score_gain"] > 0.0

    broken_resp = client.post(
        "/api/audit",
        json={"project_path": str(FIXTURES_DIR / "broken_syntax")},
    )
    assert broken_resp.status_code == 200
    broken_data = broken_resp.json()
    assert broken_data["project"]["parsed_modules"] == 1
    assert broken_data["project"]["parse_errors_count"] == 1
    assert len(broken_data["parse_errors"]) == 1

    missing_resp = client.post(
        "/api/audit",
        json={"project_path": str(tmp_path / "nonexistent_dir")},
    )
    assert missing_resp.status_code == 400


def test_get_api_self_audit() -> None:
    """GET /api/self-audit must audit src/pyoop_auditor and return a high score."""
    client = TestClient(create_app())
    response = client.get("/api/self-audit")

    assert response.status_code == 200
    payload = response.json()
    assert payload["score"]["overall_score"] >= 85.0
    assert payload["project"]["parse_errors_count"] == 0
    assert payload["project"]["total_classes"] >= 10
    assert len(payload["score"]["strengths"]) >= 3
    assert payload["score"]["weaknesses"] == []
    assert "top_wins" in payload["score"]
    assert "potential_score_gain" in payload["score"]


def test_get_api_directories_lists_subdirs_and_rejects_invalid_path(tmp_path: Path) -> None:
    """GET /api/directories must list valid subdirectories and return 400 for missing paths."""
    client = TestClient(create_app())

    resp = client.get("/api/directories", params={"path": str(FIXTURES_DIR)})
    assert resp.status_code == 200
    data = resp.json()
    assert data["current_path"] == str(FIXTURES_DIR.resolve())
    names = {entry["name"]: entry for entry in data["directories"]}
    assert {"clean_oop", "anti_pattern", "broken_syntax"}.issubset(names.keys())
    assert names["clean_oop"]["has_python"] is True

    bad_resp = client.get("/api/directories", params={"path": str(tmp_path / "does_not_exist")})
    assert bad_resp.status_code == 400


def test_post_api_pick_directory_uses_directory_picker_service(tmp_path: Path) -> None:
    """POST /api/pick-directory must return selected, cancelled, and fallback states."""

    class StubPicker(DirectoryPickerService):
        def __init__(self, response_payload: dict[str, object]) -> None:
            super().__init__(default_root=tmp_path)
            self._payload = response_payload

        def pick_native_directory(self, initial_dir: str | None = None) -> dict[str, object]:
            return dict(self._payload)

    selected_client = TestClient(
        create_app(
            directory_picker=StubPicker(
                {"path": str(tmp_path), "cancelled": False, "fallback_required": False}
            )
        )
    )
    res_selected = selected_client.post("/api/pick-directory", json={"initial_dir": str(tmp_path)})
    assert res_selected.status_code == 200
    assert res_selected.json() == {
        "path": str(tmp_path),
        "cancelled": False,
        "fallback_required": False,
    }

    cancel_client = TestClient(
        create_app(
            directory_picker=StubPicker(
                {"path": None, "cancelled": True, "fallback_required": False}
            )
        )
    )
    res_cancel = cancel_client.post("/api/pick-directory", json={})
    assert res_cancel.status_code == 200
    assert res_cancel.json()["cancelled"] is True

    fallback_client = TestClient(
        create_app(
            directory_picker=StubPicker(
                {"path": None, "cancelled": False, "fallback_required": True}
            )
        )
    )
    res_fallback = fallback_client.post("/api/pick-directory")
    assert res_fallback.status_code == 200
    assert res_fallback.json()["fallback_required"] is True
