"""Architecture graph and Mermaid.js class diagram generator."""

from __future__ import annotations

import re
from typing import Any

from pyoop_auditor.models.metadata import ClassMetadata
from pyoop_auditor.models.project import CodebaseProject


class GraphBuilder:
    """Converts a ``CodebaseProject`` into Mermaid ``classDiagram`` syntax and JSON graph data."""

    _VISIBILITY_SYMBOLS = {
        "public": "+",
        "protected": "#",
        "private": "-",
    }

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

    def _format_class_block(self, cls: ClassMetadata, node_id: str) -> list[str]:
        """Render a single Mermaid ``class`` block."""
        lines = [f"    class {node_id} {{"]
        if cls.is_abstract:
            lines.append("        <<abstract>>")

        seen_attrs: set[str] = set()
        for attr in cls.attributes[:12]:
            if attr.name in seen_attrs:
                continue
            seen_attrs.add(attr.name)
            symbol = self._VISIBILITY_SYMBOLS.get(attr.visibility, "+")
            lines.append(f"        {symbol}{self.escape_label(attr.name)}")

        for method in cls.methods[:15]:
            symbol = self._visibility_symbol(method.name)
            params = ", ".join(self.escape_label(p) for p in method.effective_parameters[:4])
            if len(method.effective_parameters) > 4:
                params = f"{params}, ..."
            suffix = "*" if method.is_abstractmethod else ""
            lines.append(f"        {symbol}{self.escape_label(method.name)}({params}){suffix}")

        lines.append("    }")
        return lines

    def build_mermaid(self, project: CodebaseProject) -> str:
        """Generate a valid Mermaid.js ``classDiagram`` string for ``project``.

        Args:
            project: Analyzed ``CodebaseProject`` instance.

        Returns:
            Mermaid.js ``classDiagram`` definition string.
        """
        classes = project.all_classes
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
                node_id = qualified if qualified not in used_ids else f"{candidate}_{cls.line_number}"
            used_ids.add(node_id)
            name_to_id.setdefault(cls.name, node_id)
            if cls.module_name:
                name_to_id[f"{cls.module_name}.{cls.name}"] = node_id
            class_node_ids.append((cls, node_id))

        lines: list[str] = ["classDiagram"]
        for cls, node_id in class_node_ids:
            lines.extend(self._format_class_block(cls, node_id))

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

    def build_json(self, project: CodebaseProject) -> dict[str, Any]:
        """Generate a structured JSON graph of classes (nodes) and inheritance (edges).

        Args:
            project: Analyzed ``CodebaseProject`` instance.

        Returns:
            Dictionary containing ``nodes`` and ``edges`` lists.
        """
        classes = project.all_classes
        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, str]] = []
        known_names: dict[str, str] = {}

        for cls in classes:
            node_id = f"{cls.module_name}.{cls.name}" if cls.module_name else cls.name
            known_names.setdefault(cls.name, node_id)
            known_names[node_id] = node_id
            nodes.append(
                {
                    "id": node_id,
                    "label": cls.name,
                    "module": cls.module_name,
                    "file_path": cls.file_path,
                    "line_number": cls.line_number,
                    "is_abstract": cls.is_abstract,
                    "methods_count": len(cls.methods),
                    "attributes_count": len(cls.attributes),
                }
            )

        seen_edges: set[tuple[str, str]] = set()
        for cls in classes:
            target_id = f"{cls.module_name}.{cls.name}" if cls.module_name else cls.name
            for base_name in cls.base_classes:
                short_base = base_name.rsplit(".", maxsplit=1)[-1]
                if short_base == "object":
                    continue
                source_id = (
                    known_names.get(base_name)
                    or known_names.get(short_base)
                    or short_base
                )
                key = (source_id, target_id)
                if key not in seen_edges:
                    seen_edges.add(key)
                    edges.append(
                        {
                            "source": source_id,
                            "target": target_id,
                            "type": "inherits",
                        }
                    )

        return {"nodes": nodes, "edges": edges}

    def build(self, project: CodebaseProject) -> dict[str, Any]:
        """Generate both Mermaid diagram text and structured JSON graph payload.

        Args:
            project: Analyzed ``CodebaseProject`` instance.

        Returns:
            Combined graph payload with ``mermaid``, ``nodes``, and ``edges``.
        """
        json_graph = self.build_json(project)
        return {
            "mermaid": self.build_mermaid(project),
            "nodes": json_graph["nodes"],
            "edges": json_graph["edges"],
        }
