"""Architecture graph and Mermaid.js class diagram generator."""

from __future__ import annotations

import re
from typing import Any, Sequence

from pyoop_auditor.models.metadata import ClassMetadata
from pyoop_auditor.models.project import CodebaseProject
from pyoop_auditor.models.score import RuleFinding


class GraphBuilder:
    """Converts a ``CodebaseProject`` into Mermaid ``classDiagram`` syntax and JSON graph data."""

    _VISIBILITY_SYMBOLS = {
        "public": "+",
        "protected": "#",
        "private": "-",
    }
    _SEVERITY_RANK = {"error": 0, "warning": 1, "info": 2}
    _EXCEPTION_BASES = frozenset(
        {
            "BaseException",
            "Exception",
            "ValueError",
            "TypeError",
            "RuntimeError",
            "KeyError",
            "IndexError",
            "OSError",
            "IOError",
            "LookupError",
            "ArithmeticError",
        }
    )

    @staticmethod
    def sanitize_identifier(raw: str) -> str:
        """Sanitize an identifier so it is always valid in Mermaid class diagrams.

        Args:
            raw: Raw Python class or identifier string.

        Returns:
            Alphanumeric/underscore identifier safe for Mermaid node IDs.
        """
        cleaned = re.sub(r"[^A-Za-z0-9_]", "_", raw.strip())
        if not cleaned:
            return "UnknownClass"
        if cleaned[0].isdigit():
            return f"Cls_{cleaned}"
        return cleaned

    @staticmethod
    def escape_label(raw: str) -> str:
        """Escape characters that could break Mermaid class member labels.

        Args:
            raw: Raw text to place inside a Mermaid class member declaration.

        Returns:
            Escaped string safe for Mermaid rendering.
        """
        return (
            raw.replace('"', "'")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("{", "(")
            .replace("}", ")")
        )

    def _visibility_symbol(self, name: str) -> str:
        """Map Python naming conventions to UML visibility symbols."""
        if name.startswith("__") and not name.endswith("__"):
            return "-"
        if name.startswith("_"):
            return "#"
        return "+"

    def _extract_package(self, module_name: str) -> str:
        """Return the top-level package group name for a dotted module path."""
        if "." in module_name:
            return module_name.split(".", maxsplit=1)[0]
        return "root"

    def _build_class_lookup(
        self, classes: tuple[ClassMetadata, ...]
    ) -> dict[str, ClassMetadata]:
        """Build a lookup map from simple and qualified class names to metadata."""
        lookup: dict[str, ClassMetadata] = {}
        for cls in classes:
            lookup.setdefault(cls.name, cls)
            if cls.module_name:
                lookup[f"{cls.module_name}.{cls.name}"] = cls
        return lookup

    def _resolve_parent(
        self, base_name: str, lookup: dict[str, ClassMetadata]
    ) -> ClassMetadata | None:
        """Resolve a base class expression to a project ``ClassMetadata`` when available."""
        if base_name in lookup:
            return lookup[base_name]
        short_name = base_name.rsplit(".", maxsplit=1)[-1]
        return lookup.get(short_name)

    def _compute_depth_for_class(
        self,
        cls: ClassMetadata,
        lookup: dict[str, ClassMetadata],
        visiting: set[tuple[str, int]],
        cache: dict[tuple[str, int], int],
    ) -> int:
        """Recursively compute cycle-safe inheritance depth for a single class."""
        key = (cls.file_path, cls.line_number)
        if key in cache:
            return cache[key]
        if key in visiting:
            return 0

        visiting.add(key)
        max_parent_depth = 0
        for base_name in cls.base_classes:
            short_base = base_name.rsplit(".", maxsplit=1)[-1]
            if short_base == "object":
                continue
            parent_cls = self._resolve_parent(base_name, lookup)
            if parent_cls is None:
                max_parent_depth = max(max_parent_depth, 1)
            else:
                parent_depth = self._compute_depth_for_class(
                    parent_cls, lookup, visiting, cache
                )
                max_parent_depth = max(max_parent_depth, 1 + parent_depth)
        visiting.remove(key)
        cache[key] = max_parent_depth
        return max_parent_depth

    def _compute_depths(
        self, classes: tuple[ClassMetadata, ...], lookup: dict[str, ClassMetadata]
    ) -> dict[tuple[str, int], int]:
        """Compute inheritance depth for every class in the project."""
        cache: dict[tuple[str, int], int] = {}
        for cls in classes:
            self._compute_depth_for_class(cls, lookup, set(), cache)
        return cache

    def _is_exception_class(
        self,
        cls: ClassMetadata,
        lookup: dict[str, ClassMetadata],
        visiting: set[tuple[str, int]] | None = None,
    ) -> bool:
        """Return True when ``cls`` derives from an exception type or follows error naming."""
        active = visiting if visiting is not None else set()
        key = (cls.file_path, cls.line_number)
        if key in active:
            return False
        if cls.name.endswith(("Error", "Exception")):
            return True

        active.add(key)
        for base_name in cls.base_classes:
            short_base = base_name.rsplit(".", maxsplit=1)[-1]
            if short_base in self._EXCEPTION_BASES or short_base.endswith(
                ("Error", "Exception")
            ):
                active.remove(key)
                return True
            parent_cls = self._resolve_parent(base_name, lookup)
            if parent_cls is not None and self._is_exception_class(
                parent_cls, lookup, active
            ):
                active.remove(key)
                return True
        active.remove(key)
        return False

    def _build_class_ranges(
        self, classes: tuple[ClassMetadata, ...]
    ) -> dict[tuple[str, int], tuple[int, int | None]]:
        """Compute inclusive line ranges ``(start_line, end_line)`` per class in each file."""
        by_file: dict[str, list[ClassMetadata]] = {}
        for cls in classes:
            by_file.setdefault(cls.file_path, []).append(cls)

        ranges: dict[tuple[str, int], tuple[int, int | None]] = {}
        for file_path, file_classes in by_file.items():
            ordered = sorted(file_classes, key=lambda item: item.line_number)
            for idx, cls in enumerate(ordered):
                end_line = (
                    ordered[idx + 1].line_number - 1
                    if idx + 1 < len(ordered)
                    else None
                )
                ranges[(file_path, cls.line_number)] = (cls.line_number, end_line)
        return ranges

    def _map_findings_to_classes(
        self,
        classes: tuple[ClassMetadata, ...],
        ranges: dict[tuple[str, int], tuple[int, int | None]],
        findings: Sequence[RuleFinding],
    ) -> dict[tuple[str, int], tuple[int, str | None]]:
        """Map findings to owning classes using file path and class line ranges."""
        classes_by_file: dict[str, list[ClassMetadata]] = {}
        for cls in classes:
            classes_by_file.setdefault(cls.file_path, []).append(cls)

        counts: dict[tuple[str, int], int] = {}
        worst_sev: dict[tuple[str, int], str] = {}

        for finding in findings:
            candidates = classes_by_file.get(finding.file_path)
            if not candidates:
                continue
            for cls in candidates:
                key = (cls.file_path, cls.line_number)
                start_line, end_line = ranges[key]
                in_end = end_line is None or finding.line_number <= end_line
                if start_line <= finding.line_number and in_end:
                    counts[key] = counts.get(key, 0) + 1
                    prev = worst_sev.get(key)
                    if prev is None or self._SEVERITY_RANK.get(
                        finding.severity, 9
                    ) < self._SEVERITY_RANK.get(prev, 9):
                        worst_sev[key] = finding.severity
                    break

        return {
            key: (counts.get(key, 0), worst_sev.get(key))
            for key in ranges
        }

    def _format_class_block(
        self, cls: ClassMetadata, node_id: str, detail: str = "full"
    ) -> list[str]:
        """Render a single Mermaid ``class`` block at the requested detail level."""
        lines = [f"    class {node_id} {{"]
        if cls.is_abstract:
            lines.append("        <<abstract>>")

        if detail == "names":
            lines.append("    }")
            return lines

        seen_attrs: set[str] = set()
        attr_limit = 8 if detail == "public" else 12
        for attr in cls.attributes:
            if detail == "public" and attr.visibility == "private":
                continue
            if attr.name in seen_attrs:
                continue
            seen_attrs.add(attr.name)
            symbol = self._VISIBILITY_SYMBOLS.get(attr.visibility, "+")
            lines.append(f"        {symbol}{self.escape_label(attr.name)}")
            if len(seen_attrs) >= attr_limit:
                break

        method_limit = 10 if detail == "public" else 15
        emitted_methods = 0
        for method in cls.methods:
            if detail == "public" and not method.is_public and not method.is_dunder:
                continue
            symbol = self._visibility_symbol(method.name)
            params = ", ".join(
                self.escape_label(p) for p in method.effective_parameters[:4]
            )
            if len(method.effective_parameters) > 4:
                params = f"{params}, ..."
            suffix = "*" if method.is_abstractmethod else ""
            lines.append(
                f"        {symbol}{self.escape_label(method.name)}({params}){suffix}"
            )
            emitted_methods += 1
            if emitted_methods >= method_limit:
                break

        lines.append("    }")
        return lines

    def build_mermaid(
        self,
        project: CodebaseProject,
        detail: str = "full",
        package: str | None = None,
    ) -> str:
        """Generate a valid Mermaid.js ``classDiagram`` string for ``project``.

        Args:
            project: Analyzed ``CodebaseProject`` instance.
            detail: Member detail level (``"names"``, ``"public"``, or ``"full"``).
            package: Optional top-level package filter.

        Returns:
            Mermaid.js ``classDiagram`` definition string.
        """
        classes = project.all_classes
        if package is not None:
            classes = tuple(
                cls
                for cls in classes
                if self._extract_package(cls.module_name) == package
            )
        if not classes:
            return "classDiagram\n    class EmptyProject {\n        +No classes discovered\n    }"

        name_to_id: dict[str, str] = {}
        used_ids: set[str] = set()
        class_node_ids: list[tuple[ClassMetadata, str]] = []

        for cls in classes:
            candidate = self.sanitize_identifier(cls.name)
            node_id = candidate
            if node_id in used_ids:
                qualified = self.sanitize_identifier(f"{cls.module_name}_{cls.name}")
                node_id = (
                    qualified
                    if qualified not in used_ids
                    else f"{candidate}_{cls.line_number}"
                )
            used_ids.add(node_id)
            name_to_id.setdefault(cls.name, node_id)
            if cls.module_name:
                name_to_id[f"{cls.module_name}.{cls.name}"] = node_id
            class_node_ids.append((cls, node_id))

        lines: list[str] = ["classDiagram"]
        for cls, node_id in class_node_ids:
            lines.extend(self._format_class_block(cls, node_id, detail=detail))

        seen_edges: set[tuple[str, str]] = set()
        for cls, child_id in class_node_ids:
            for base_name in cls.base_classes:
                short_base = base_name.rsplit(".", maxsplit=1)[-1]
                if short_base == "object":
                    continue
                parent_id = (
                    name_to_id.get(base_name)
                    or name_to_id.get(short_base)
                    or self.sanitize_identifier(short_base)
                )
                edge = (parent_id, child_id)
                if edge not in seen_edges and parent_id != child_id:
                    seen_edges.add(edge)
                    lines.append(f"    {parent_id} <|-- {child_id}")

        return "\n".join(lines)

    def _serialize_attributes(self, cls: ClassMetadata) -> list[dict[str, Any]]:
        """Serialize unique class/instance attributes for UI inspector display."""
        prop_names = cls.property_names
        items: list[dict[str, Any]] = []
        seen: set[str] = set()
        for attr in cls.attributes:
            if attr.name in seen:
                continue
            seen.add(attr.name)
            items.append(
                {
                    "name": attr.name,
                    "visibility": attr.visibility,
                    "is_property_backed": attr.logical_name in prop_names,
                }
            )
        return items

    def _serialize_methods(self, cls: ClassMetadata) -> list[dict[str, Any]]:
        """Serialize method metadata for UI inspector display."""
        return [
            {
                "name": method.name,
                "visibility": self._visibility_symbol(method.name),
                "params": list(method.effective_parameters),
                "is_abstract": method.is_abstractmethod,
                "is_property": method.is_property,
                "is_static": method.is_staticmethod,
                "is_classmethod": method.is_classmethod,
            }
            for method in cls.methods
        ]

    def build_json(
        self,
        project: CodebaseProject,
        findings: Sequence[RuleFinding] | None = None,
    ) -> dict[str, Any]:
        """Generate an enriched JSON graph of classes, external bases, packages, and edges.

        Args:
            project: Analyzed ``CodebaseProject`` instance.
            findings: Optional sequence of ``RuleFinding`` objects to map onto class nodes.

        Returns:
            Dictionary containing ``nodes``, ``edges``, and ``packages`` lists.
        """
        classes = project.all_classes
        lookup = self._build_class_lookup(classes)
        depths = self._compute_depths(classes, lookup)
        ranges = self._build_class_ranges(classes)
        finding_stats = self._map_findings_to_classes(
            classes, ranges, findings if findings is not None else ()
        )

        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, str]] = []
        known_names: dict[str, str] = {}
        package_counts: dict[str, int] = {}
        external_bases: dict[str, str] = {}

        for cls in classes:
            node_id = f"{cls.module_name}.{cls.name}" if cls.module_name else cls.name
            known_names.setdefault(cls.name, node_id)
            known_names[node_id] = node_id

        seen_edges: set[tuple[str, str]] = set()
        subclass_counts: dict[str, int] = {}

        for cls in classes:
            target_id = f"{cls.module_name}.{cls.name}" if cls.module_name else cls.name
            for base_name in cls.base_classes:
                short_base = base_name.rsplit(".", maxsplit=1)[-1]
                if short_base == "object":
                    continue
                if base_name in known_names:
                    source_id = known_names[base_name]
                elif short_base in known_names:
                    source_id = known_names[short_base]
                else:
                    source_id = f"ext.{short_base}"
                    external_bases[source_id] = short_base
                key = (source_id, target_id)
                if key not in seen_edges and source_id != target_id:
                    seen_edges.add(key)
                    subclass_counts[source_id] = subclass_counts.get(source_id, 0) + 1
                    edges.append(
                        {
                            "source": source_id,
                            "target": target_id,
                            "type": "inherits",
                        }
                    )

        for cls in classes:
            node_id = f"{cls.module_name}.{cls.name}" if cls.module_name else cls.name
            package = self._extract_package(cls.module_name)
            package_counts[package] = package_counts.get(package, 0) + 1
            key = (cls.file_path, cls.line_number)
            _, end_line = ranges[key]
            f_count, f_sev = finding_stats.get(key, (0, None))
            if self._is_exception_class(cls, lookup):
                kind = "exception"
            elif cls.is_abstract:
                kind = "abstract"
            else:
                kind = "class"

            nodes.append(
                {
                    "id": node_id,
                    "label": cls.name,
                    "module": cls.module_name,
                    "package": package,
                    "file_path": cls.file_path,
                    "line_number": cls.line_number,
                    "end_line": end_line,
                    "is_abstract": cls.is_abstract,
                    "is_external": False,
                    "kind": kind,
                    "depth": depths.get(key, 0),
                    "methods_count": len(cls.methods),
                    "attributes_count": len(cls.attributes),
                    "attributes": self._serialize_attributes(cls),
                    "methods": self._serialize_methods(cls),
                    "subclass_count": subclass_counts.get(node_id, 0),
                    "findings_count": f_count,
                    "worst_severity": f_sev,
                }
            )

        for ext_id, ext_label in sorted(external_bases.items()):
            nodes.append(
                {
                    "id": ext_id,
                    "label": ext_label,
                    "module": "external",
                    "package": "external",
                    "file_path": "",
                    "line_number": 0,
                    "end_line": None,
                    "is_abstract": ext_label in {"ABC", "ABCMeta", "Protocol"},
                    "is_external": True,
                    "kind": "external",
                    "depth": 0,
                    "methods_count": 0,
                    "attributes_count": 0,
                    "attributes": [],
                    "methods": [],
                    "subclass_count": subclass_counts.get(ext_id, 0),
                    "findings_count": 0,
                    "worst_severity": None,
                }
            )

        packages = [
            {"id": pkg, "label": pkg, "class_count": count}
            for pkg, count in sorted(package_counts.items())
        ]
        return {"nodes": nodes, "edges": edges, "packages": packages}

    def build(
        self,
        project: CodebaseProject,
        findings: Sequence[RuleFinding] | None = None,
    ) -> dict[str, Any]:
        """Generate Mermaid diagram variants and structured JSON graph payload.

        Args:
            project: Analyzed ``CodebaseProject`` instance.
            findings: Optional sequence of ``RuleFinding`` objects to map onto nodes.

        Returns:
            Combined graph payload with ``mermaid``, ``mermaid_public``, ``nodes``,
            ``edges``, and ``packages``.
        """
        json_graph = self.build_json(project, findings=findings)
        return {
            "mermaid": self.build_mermaid(project),
            "mermaid_public": self.build_mermaid(project, detail="public"),
            "nodes": json_graph["nodes"],
            "edges": json_graph["edges"],
            "packages": json_graph["packages"],
        }
