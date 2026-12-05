"""Tests verifying that compiled Tailwind CSS includes classes used by the dashboard."""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_CSS = PROJECT_ROOT / "src" / "pyoop_auditor" / "web" / "static" / "css" / "output.css"
TEMPLATES_DIR = PROJECT_ROOT / "src" / "pyoop_auditor" / "web" / "templates"
JS_DIR = PROJECT_ROOT / "src" / "pyoop_auditor" / "web" / "static" / "js"


def test_output_css_contains_sentinel_classes() -> None:
    """Compiled output.css must contain key layout and component classes used in UI files."""
    css_text = OUTPUT_CSS.read_text(encoding="utf-8")
    source_text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in [*TEMPLATES_DIR.glob("*.html"), *JS_DIR.glob("*.js")]
    )

    sentinel_classes = [
        ("panel-card", ".panel-card"),
        ("insight-item-good", ".insight-item-good"),
        ("chip-good", ".chip-good"),
        ("tab-btn", ".tab-btn"),
        ("skeleton", ".skeleton"),
        ("arch-fullscreen", ".arch-fullscreen"),
        ("dark:bg-slate-950", r".dark\:bg-slate-950:is(.dark *)"),
        ("space-y-3", ".space-y-3"),
        ("p-3", ".p-3"),
        ("shrink-0", ".shrink-0"),
        ("lg:grid-cols-2", r".lg\:grid-cols-2"),
        ("border-emerald-500/30", r".border-emerald-500\/30"),
        ("dark:bg-slate-950/75", r".dark\:bg-slate-950\/75:is(.dark *)"),
    ]

    for raw_cls, compiled_selector in sentinel_classes:
        if raw_cls in source_text:
            assert compiled_selector in css_text, (
                f"Class '{raw_cls}' is used in templates/JS but missing from output.css. "
                "Run 'npm run build:css'."
            )
