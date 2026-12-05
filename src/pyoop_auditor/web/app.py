"""FastAPI application and REST API endpoints for PyOOP-Auditor."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from pyoop_auditor.engine import AuditEngine
from pyoop_auditor.exceptions import IngestionError, RuleEvaluationError
from pyoop_auditor.web.directory_picker import DirectoryPickerService

_WEB_DIR = Path(__file__).resolve().parent
_STATIC_DIR = _WEB_DIR / "static"
_TEMPLATES_DIR = _WEB_DIR / "templates"
_SELF_PACKAGE_DIR = _WEB_DIR.parent


class AuditRequest(BaseModel):
    """Request payload specifying a local directory path to audit."""

    project_path: str = Field(
        ...,
        min_length=1,
        description="Local filesystem path to the Python directory to audit.",
    )


class PickDirectoryRequest(BaseModel):
    """Optional starting directory payload for the native folder picker."""

    initial_dir: str | None = Field(
        default=None,
        description="Optional starting directory for the folder picker.",
    )


def create_app(
    engine: AuditEngine | None = None,
    directory_picker: DirectoryPickerService | None = None,
) -> FastAPI:
    """Create and configure the PyOOP-Auditor FastAPI application.

    Args:
        engine: Optional pre-configured ``AuditEngine`` instance.
        directory_picker: Optional ``DirectoryPickerService`` instance.

    Returns:
        Configured ``FastAPI`` application instance.
    """
    audit_engine = engine if engine is not None else AuditEngine()
    picker = (
        directory_picker
        if directory_picker is not None
        else DirectoryPickerService(default_root=_SELF_PACKAGE_DIR.parent)
    )
    application = FastAPI(
        title="PyOOP-Auditor",
        description="Static AST-based Object-Oriented Programming audit and architecture visualizer.",
        version="1.0.0",
    )

    application.mount(
        "/static",
        StaticFiles(directory=str(_STATIC_DIR)),
        name="static",
    )
    templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))

    @application.get("/", response_class=HTMLResponse)
    async def render_dashboard(request: Request) -> HTMLResponse:
        """Render the interactive PyOOP-Auditor web dashboard.

        Args:
            request: Incoming FastAPI request object.

        Returns:
            Rendered HTML dashboard page.
        """
        return templates.TemplateResponse(
            request=request,
            name="dashboard.html",
            context={"default_path": str(_SELF_PACKAGE_DIR)},
        )

    @application.post("/api/audit")
    async def run_audit_endpoint(payload: AuditRequest) -> dict[str, Any]:
        """Run a static OOP audit against the requested local directory.

        Args:
            payload: Request payload containing ``project_path``.

        Returns:
            Full JSON audit report including scores, findings, and Mermaid graph.

        Raises:
            HTTPException: 400 if target path is invalid, 500 on internal rule failure.
        """
        try:
            return audit_engine.run_audit(payload.project_path)
        except IngestionError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except RuleEvaluationError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @application.get("/api/self-audit")
    async def run_self_audit() -> dict[str, Any]:
        """Audit PyOOP-Auditor's own ``src/pyoop_auditor`` package for instant demoing.

        Returns:
            Full JSON audit report of PyOOP-Auditor itself.

        Raises:
            HTTPException: 500 if self-audit unexpectedly fails.
        """
        try:
            return audit_engine.run_audit(str(_SELF_PACKAGE_DIR))
        except (IngestionError, RuleEvaluationError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @application.post("/api/pick-directory")
    async def pick_directory_endpoint(
        payload: PickDirectoryRequest | None = None,
    ) -> dict[str, Any]:
        """Open the native OS file manager folder picker and return the selected path.

        Args:
            payload: Optional request body specifying ``initial_dir``.

        Returns:
            Dictionary with ``path``, ``cancelled``, and ``fallback_required``.
        """
        initial = payload.initial_dir if payload is not None else None
        return await asyncio.to_thread(picker.pick_native_directory, initial)

    @application.get("/api/directories")
    async def list_directories_endpoint(path: str | None = None) -> dict[str, Any]:
        """List non-hidden subdirectories for the in-app directory browser fallback.

        Args:
            path: Optional local directory path to browse.

        Returns:
            Directory listing payload with ``current_path``, ``parent_path``, and ``directories``.

        Raises:
            HTTPException: 400 if the requested path does not exist or is not a directory.
        """
        try:
            return picker.list_directories(path)
        except IngestionError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return application


app = create_app()
