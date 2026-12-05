"""Command-line interface for PyOOP-Auditor."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

import uvicorn

from pyoop_auditor.engine import AuditEngine
from pyoop_auditor.exceptions import PyOOPAuditorError


def format_terminal_report(report: dict[str, Any]) -> str:
    """Format an audit report dictionary as a concise terminal summary.

    Args:
        report: Audit report returned by ``AuditEngine.run_audit``.

    Returns:
        Multi-line human-readable summary string.
    """
    project = report["project"]
    score = report["score"]
    parse_errors = report["parse_errors"]
    lines: list[str] = [
        "=" * 72,
        "PyOOP-Auditor Static Analysis Report",
        "=" * 72,
        f"Target Path   : {project['root_path']}",
        f"Files Scanned : {project['total_files']} "
        f"(Parsed: {project['parsed_modules']}, Parse Errors: {project['parse_errors_count']})",
        f"Classes Found : {project['total_classes']}",
        f"Overall Score : {score['overall_score']:.2f} / 100.00 (Grade {score['grade']})",
        "-" * 72,
        "OOP Pillar Breakdown:",
    ]

    for rule in score["rule_results"]:
        lines.append(
            f"  - {rule['category']:<20} {rule['score']:6.2f}/100  "
            f"(weight {rule['weight']:.0%}, findings: {rule['findings_count']})"
        )

    strengths = score.get("strengths", [])
    weaknesses = score.get("weaknesses", [])
    if strengths or weaknesses:
        lines.append("-" * 72)
        if strengths:
            lines.append("What's Good (Strengths):")
            for item in strengths:
                lines.append(f"  + [{item['metric_badge']}] {item['title']}: {item['detail']}")
        if weaknesses:
            lines.append("What's Bad (Weaknesses):")
            for item in weaknesses:
                lines.append(f"  - [{item['metric_badge']}] {item['title']}: {item['detail']}")

    top_wins = score.get("top_wins", [])
    if top_wins:
        gain = score.get("potential_score_gain", 0.0)
        lines.append("-" * 72)
        lines.append(
            f"Top {len(top_wins)} Refactoring Wins (est. +{gain:.2f} pts total):"
        )
        for idx, win in enumerate(top_wins, start=1):
            lines.append(
                f"  {idx}. [+{win['estimated_impact']:.2f} pts] {win['file_path']}:{win['line_number']} "
                f"({win['rule_name']}) - {win['message']}"
            )

    if parse_errors:
        lines.append("-" * 72)
        lines.append(f"Non-Fatal Parse Errors ({len(parse_errors)}):")
        for err in parse_errors:
            loc = f":{err['line_number']}" if err.get("line_number") else ""
            lines.append(f"  [PARSE] {err['file_path']}{loc} -> {err['reason']}")

    findings = score["findings"]
    lines.append("-" * 72)
    lines.append(f"Diagnostics ({len(findings)} findings):")
    if not findings:
        lines.append("  No OOP issues detected.")
    else:
        for finding in findings[:30]:
            lines.append(
                f"  [{finding['severity'].upper():<7}] {finding['file_path']}:{finding['line_number']} "
                f"({finding['rule_name']}) - {finding['message']}"
            )
            lines.append(f"            Fix: {finding['recommendation']}")
        if len(findings) > 30:
            lines.append(f"  ... and {len(findings) - 30} more findings (use --json for full output).")

    lines.append("=" * 72)
    return "\n".join(lines)


def build_argument_parser() -> argparse.ArgumentParser:
    """Create and configure the top-level CLI argument parser.

    Returns:
        Configured ``argparse.ArgumentParser`` instance.
    """
    parser = argparse.ArgumentParser(
        prog="pyoop-auditor",
        description="Static AST-based Object-Oriented Programming auditor and visualizer.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    audit_parser = subparsers.add_parser(
        "audit",
        help="Run a static OOP audit against a local Python directory.",
    )
    audit_parser.add_argument(
        "path",
        help="Path to the Python codebase directory to audit.",
    )
    audit_parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit full JSON output instead of a formatted terminal summary.",
    )
    audit_parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional file path to write JSON report output.",
    )

    serve_parser = subparsers.add_parser(
        "serve",
        help="Launch the interactive PyOOP-Auditor FastAPI web dashboard.",
    )
    serve_parser.add_argument("--host", default="127.0.0.1", help="Bind host address.")
    serve_parser.add_argument("--port", type=int, default=8000, help="Bind port number.")
    serve_parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable Uvicorn auto-reload for development.",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point dispatching ``audit`` and ``serve`` commands.

    Args:
        argv: Optional sequence of CLI arguments (defaults to ``sys.argv[1:]``).

    Returns:
        Process exit code (0 on success, non-zero on error).
    """
    parser = build_argument_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.command == "audit":
        engine = AuditEngine()
        try:
            report = engine.run_audit(args.path)
        except PyOOPAuditorError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

        if args.output is not None:
            args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")

        if args.as_json:
            print(json.dumps(report, indent=2))
        else:
            print(format_terminal_report(report))
        return 0

    if args.command == "serve":
        uvicorn.run(
            "pyoop_auditor.web.app:app",
            host=args.host,
            port=args.port,
            reload=args.reload,
        )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
