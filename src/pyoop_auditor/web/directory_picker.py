"""Native OS directory picker and safe in-app directory listing service."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from pyoop_auditor.exceptions import IngestionError


class DirectoryPickerService:
    """Provides native File Manager folder selection and safe local directory browsing."""

    _IGNORED_DIR_NAMES = frozenset(
        {"__pycache__", "node_modules", "venv", "env", "build", "dist"}
    )

    def __init__(self, default_root: Path | None = None) -> None:
        """Initialize the directory picker with a default starting directory.

        Args:
            default_root: Optional fallback root directory when no initial path is provided.
        """
        base = default_root if default_root is not None else Path.home()
        self._default_root: Path = base.expanduser().resolve()

    @property
    def default_root(self) -> Path:
        """Return the configured default root directory."""
        return self._default_root

    def _resolve_start_dir(self, initial_dir: str | None) -> Path:
        """Resolve an existing starting directory for the folder picker."""
        if initial_dir and initial_dir.strip():
            try:
                candidate = Path(initial_dir.strip()).expanduser().resolve()
                if candidate.is_dir():
                    return candidate
                if candidate.parent.is_dir():
                    return candidate.parent
            except OSError:
                return Path.home()
        if self._default_root.is_dir():
            return self._default_root
        return Path.home()

    def _has_python_markers(self, directory: Path) -> bool:
        """Return True if ``directory`` directly contains Python source or project files."""
        try:
            for entry in directory.iterdir():
                if entry.is_file() and (
                    entry.suffix == ".py" or entry.name == "pyproject.toml"
                ):
                    return True
        except OSError:
            return False
        return False

    def _pick_linux(self, start_dir: Path) -> dict[str, Any]:
        """Launch a Linux desktop folder chooser via ``zenity`` or ``kdialog``."""
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            return {"path": None, "cancelled": False, "fallback_required": True}

        zenity_bin = shutil.which("zenity")
        if zenity_bin:
            result = subprocess.run(
                [
                    zenity_bin,
                    "--file-selection",
                    "--directory",
                    "--title=Select Python Project Folder",
                    f"--filename={start_dir}/",
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=300,
            )
            if result.returncode == 0 and result.stdout.strip():
                chosen = Path(result.stdout.strip()).expanduser().resolve()
                return {"path": str(chosen), "cancelled": False, "fallback_required": False}
            if result.returncode in (1, 5):
                return {"path": None, "cancelled": True, "fallback_required": False}

        kdialog_bin = shutil.which("kdialog")
        if kdialog_bin:
            result = subprocess.run(
                [
                    kdialog_bin,
                    "--getexistingdirectory",
                    str(start_dir),
                    "--title",
                    "Select Python Project Folder",
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=300,
            )
            if result.returncode == 0 and result.stdout.strip():
                chosen = Path(result.stdout.strip()).expanduser().resolve()
                return {"path": str(chosen), "cancelled": False, "fallback_required": False}
            if result.returncode == 1:
                return {"path": None, "cancelled": True, "fallback_required": False}

        return {"path": None, "cancelled": False, "fallback_required": True}

    def _pick_macos(self, start_dir: Path) -> dict[str, Any]:
        """Launch the macOS Finder folder chooser via ``osascript``."""
        osascript_bin = shutil.which("osascript")
        if not osascript_bin:
            return {"path": None, "cancelled": False, "fallback_required": True}

        escaped_dir = str(start_dir).replace('"', '\\"')
        script = (
            'POSIX path of (choose folder with prompt "Select Python Project Folder" '
            f'default location POSIX file "{escaped_dir}")'
        )
        result = subprocess.run(
            [osascript_bin, "-e", script],
            capture_output=True,
            text=True,
            check=False,
            timeout=300,
        )
        if result.returncode == 0 and result.stdout.strip():
            chosen = Path(result.stdout.strip()).expanduser().resolve()
            return {"path": str(chosen), "cancelled": False, "fallback_required": False}
        if "-128" in result.stderr:
            return {"path": None, "cancelled": True, "fallback_required": False}
        return {"path": None, "cancelled": False, "fallback_required": True}

    def _pick_windows(self, start_dir: Path) -> dict[str, Any]:
        """Launch the Windows folder browser dialog via PowerShell."""
        ps_bin = shutil.which("powershell")
        if not ps_bin:
            return {"path": None, "cancelled": False, "fallback_required": True}

        escaped_dir = str(start_dir).replace("'", "''")
        ps_cmd = (
            "Add-Type -AssemblyName System.Windows.Forms; "
            "$d = New-Object System.Windows.Forms.FolderBrowserDialog; "
            "$d.Description = 'Select Python Project Folder'; "
            f"$d.SelectedPath = '{escaped_dir}'; "
            "if ($d.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { "
            "Write-Output $d.SelectedPath } else { exit 1 }"
        )
        result = subprocess.run(
            [ps_bin, "-NoProfile", "-Sta", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            check=False,
            timeout=300,
        )
        if result.returncode == 0 and result.stdout.strip():
            chosen = Path(result.stdout.strip()).expanduser().resolve()
            return {"path": str(chosen), "cancelled": False, "fallback_required": False}
        if result.returncode == 1:
            return {"path": None, "cancelled": True, "fallback_required": False}
        return {"path": None, "cancelled": False, "fallback_required": True}

    def pick_native_directory(self, initial_dir: str | None = None) -> dict[str, Any]:
        """Open the OS file manager folder chooser and return the selected path.

        Args:
            initial_dir: Optional starting directory path.

        Returns:
            Dictionary with ``path``, ``cancelled``, and ``fallback_required`` flags.
        """
        start_dir = self._resolve_start_dir(initial_dir)
        try:
            if sys.platform.startswith("linux"):
                return self._pick_linux(start_dir)
            if sys.platform == "darwin":
                return self._pick_macos(start_dir)
            if sys.platform == "win32":
                return self._pick_windows(start_dir)
        except (subprocess.SubprocessError, OSError):
            return {"path": None, "cancelled": False, "fallback_required": True}
        return {"path": None, "cancelled": False, "fallback_required": True}

    def list_directories(self, raw_path: str | None = None) -> dict[str, Any]:
        """List non-hidden subdirectories for the in-app directory browser fallback.

        Args:
            raw_path: Target directory path, or ``None`` to list ``default_root``.

        Returns:
            Dictionary containing ``current_path``, ``parent_path``, ``home_path``,
            ``python_files_count``, and sorted ``directories`` entries.

        Raises:
            IngestionError: If ``raw_path`` does not exist or is not a directory.
        """
        if raw_path and raw_path.strip():
            target = Path(raw_path.strip()).expanduser().resolve()
        else:
            target = self._default_root

        if not target.exists():
            raise IngestionError(str(target), "Directory not found.")
        if not target.is_dir():
            raise IngestionError(str(target), "Path is not a directory.")

        directories: list[dict[str, Any]] = []
        python_files_count = 0

        try:
            entries = list(target.iterdir())
        except OSError:
            entries = []

        for entry in entries:
            try:
                if entry.is_file() and entry.suffix == ".py":
                    python_files_count += 1
                elif entry.is_dir():
                    if entry.name.startswith(".") or entry.name in self._IGNORED_DIR_NAMES:
                        continue
                    directories.append(
                        {
                            "name": entry.name,
                            "path": str(entry),
                            "has_python": self._has_python_markers(entry),
                        }
                    )
            except OSError:
                continue

        directories.sort(key=lambda item: item["name"].lower())
        parent_path = str(target.parent) if target.parent != target else None

        return {
            "current_path": str(target),
            "parent_path": parent_path,
            "home_path": str(Path.home()),
            "python_files_count": python_files_count,
            "directories": directories,
        }
