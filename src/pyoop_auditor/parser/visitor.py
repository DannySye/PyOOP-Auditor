"""Static AST visitor and project parser for PyOOP-Auditor.

All source inspection is strictly static via Python's built-in ``ast.parse()``.
Target files are never imported, executed, or evaluated.
"""

from __future__ import annotations

import ast
from pathlib import Path

from pyoop_auditor.exceptions import ModuleParseError
from pyoop_auditor.models.metadata import (
    AttributeMetadata,
    ClassMetadata,
    ExceptionHandlerMetadata,
    MethodMetadata,
    ParsedModule,
)
from pyoop_auditor.models.project import CodebaseProject


def _resolve_expr_name(node: ast.AST) -> str:
    """Resolve an AST expression node into a readable dotted name."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _resolve_expr_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr
    if isinstance(node, ast.Subscript):
        return _resolve_expr_name(node.value)
    if isinstance(node, ast.Call):
        return _resolve_expr_name(node.func)
    if isinstance(node, ast.Constant):
        return repr(node.value)
    return ast.unparse(node) if hasattr(ast, "unparse") else "<expr>"


def _classify_visibility(name: str) -> str:
    """Classify Python identifier visibility by leading underscore convention."""
    if name.startswith("__") and not name.endswith("__"):
        return "private"
    if name.startswith("_"):
        return "protected"
    return "public"


def _is_dunder(name: str) -> bool:
    """Return True if an identifier is a Python dunder name."""
    return len(name) > 4 and name.startswith("__") and name.endswith("__")


def _extract_method_metadata(node: ast.FunctionDef | ast.AsyncFunctionDef) -> MethodMetadata:
    """Extract ``MethodMetadata`` from a function or async function AST node."""
    pos_params = [arg.arg for arg in node.args.posonlyargs] + [
        arg.arg for arg in node.args.args
    ]
    decorators = tuple(_resolve_expr_name(dec) for dec in node.decorator_list)
    return MethodMetadata(
        name=node.name,
        parameters=tuple(pos_params),
        defaults_count=len(node.args.defaults),
        has_varargs=node.args.vararg is not None,
        has_kwargs=node.args.kwarg is not None,
        kwonly_count=len(node.args.kwonlyargs),
        decorators=decorators,
        has_docstring=ast.get_docstring(node, clean=False) is not None,
        line_number=node.lineno,
        is_async=isinstance(node, ast.AsyncFunctionDef),
    )


def _is_swallowed_body(body: list[ast.stmt]) -> bool:
    """Return True when an exception handler body only contains ``pass`` or ``...``."""
    if not body:
        return True
    for stmt in body:
        if isinstance(stmt, ast.Pass):
            continue
        if (
            isinstance(stmt, ast.Expr)
            and isinstance(stmt.value, ast.Constant)
            and stmt.value.value is ...
        ):
            continue
        return False
    return True


def _contains_raise(nodes: list[ast.stmt]) -> bool:
    """Return True if any statement within the handler raises an exception."""
    stack: list[ast.AST] = list(nodes)
    while stack:
        current = stack.pop()
        if isinstance(current, ast.Raise):
            return True
        if isinstance(current, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        stack.extend(ast.iter_child_nodes(current))
    return False


class _ClassAccumulator:
    """Internal mutable collector for a class currently being visited."""

    def __init__(
        self,
        name: str,
        module_name: str,
        file_path: str,
        line_number: int,
        base_classes: tuple[str, ...],
        decorators: tuple[str, ...],
        has_docstring: bool,
        has_abc_metaclass: bool,
    ) -> None:
        """Initialize the class accumulator."""
        self._name = name
        self._module_name = module_name
        self._file_path = file_path
        self._line_number = line_number
        self._base_classes = base_classes
        self._decorators = decorators
        self._has_docstring = has_docstring
        self._has_abc_metaclass = has_abc_metaclass
        self._methods: list[MethodMetadata] = []
        self._attributes: dict[tuple[str, bool], AttributeMetadata] = {}

    @property
    def name(self) -> str:
        """Return the class name."""
        return self._name

    def add_method(self, method: MethodMetadata) -> None:
        """Record a method belonging directly to this class."""
        self._methods.append(method)

    def add_attribute(self, attr: AttributeMetadata) -> None:
        """Record the first occurrence of an attribute on this class."""
        key = (attr.name, attr.is_class_attribute)
        if key not in self._attributes:
            self._attributes[key] = attr

    def freeze(self) -> ClassMetadata:
        """Convert accumulated state into an immutable ``ClassMetadata`` instance."""
        return ClassMetadata(
            name=self._name,
            module_name=self._module_name,
            file_path=self._file_path,
            line_number=self._line_number,
            base_classes=self._base_classes,
            methods=tuple(self._methods),
            attributes=tuple(self._attributes.values()),
            decorators=self._decorators,
            has_docstring=self._has_docstring,
            has_abc_metaclass=self._has_abc_metaclass,
        )


class ASTCodebaseVisitor(ast.NodeVisitor):
    """AST visitor extracting OOP structures from a single Python module."""

    def __init__(self, file_path: str, module_name: str) -> None:
        """Initialize the AST visitor for a target module.

        Args:
            file_path: Path to the Python file being analyzed.
            module_name: Dotted module name relative to project root.
        """
        self._file_path = str(file_path)
        self._module_name = str(module_name)
        self._classes: list[ClassMetadata] = []
        self._functions: list[MethodMetadata] = []
        self._exception_handlers: list[ExceptionHandlerMetadata] = []
        self._class_stack: list[_ClassAccumulator] = []
        self._scope_stack: list[str] = [self._module_name]
        self._function_depth: int = 0

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        """Visit a class definition and collect its bases, methods, and attributes.

        Args:
            node: AST ``ClassDef`` node.
        """
        bases = tuple(_resolve_expr_name(base) for base in node.bases)
        decorators = tuple(_resolve_expr_name(dec) for dec in node.decorator_list)
        has_abc_metaclass = any(
            kw.arg == "metaclass" and _resolve_expr_name(kw.value).endswith("ABCMeta")
            for kw in node.keywords
        )

        accumulator = _ClassAccumulator(
            name=node.name,
            module_name=self._module_name,
            file_path=self._file_path,
            line_number=node.lineno,
            base_classes=bases,
            decorators=decorators,
            has_docstring=ast.get_docstring(node, clean=False) is not None,
            has_abc_metaclass=has_abc_metaclass,
        )

        self._class_stack.append(accumulator)
        self._scope_stack.append(node.name)
        saved_fn_depth = self._function_depth
        self._function_depth = 0
        try:
            self.generic_visit(node)
        finally:
            self._function_depth = saved_fn_depth
            self._scope_stack.pop()
            finished = self._class_stack.pop()
            self._classes.append(finished.freeze())

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        """Visit a synchronous function or method definition.

        Args:
            node: AST ``FunctionDef`` node.
        """
        self._visit_callable(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        """Visit an asynchronous function or method definition.

        Args:
            node: AST ``AsyncFunctionDef`` node.
        """
        self._visit_callable(node)

    def _visit_callable(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        """Record a method or top-level function and descend into its body."""
        metadata = _extract_method_metadata(node)
        if self._function_depth == 0:
            if self._class_stack:
                self._class_stack[-1].add_method(metadata)
            else:
                self._functions.append(metadata)

        self._function_depth += 1
        self._scope_stack.append(node.name)
        try:
            self.generic_visit(node)
        finally:
            self._scope_stack.pop()
            self._function_depth -= 1

    def visit_Assign(self, node: ast.Assign) -> None:
        """Visit an assignment statement to capture ``self.<attr>`` and class attributes.

        Args:
            node: AST ``Assign`` node.
        """
        if self._class_stack:
            for target in node.targets:
                self._record_target_attribute(target, node.lineno)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        """Visit an annotated assignment to capture ``self.<attr>`` and class attributes.

        Args:
            node: AST ``AnnAssign`` node.
        """
        if self._class_stack:
            self._record_target_attribute(node.target, node.lineno)
        self.generic_visit(node)

    def visit_AugAssign(self, node: ast.AugAssign) -> None:
        """Visit an augmented assignment to capture ``self.<attr>`` mutations.

        Args:
            node: AST ``AugAssign`` node.
        """
        if self._class_stack:
            self._record_target_attribute(node.target, node.lineno)
        self.generic_visit(node)

    def _record_target_attribute(self, target: ast.AST, line_number: int) -> None:
        """Inspect an assignment target and record instance or class attributes."""
        current_class = self._class_stack[-1]
        if (
            isinstance(target, ast.Attribute)
            and isinstance(target.value, ast.Name)
            and target.value.id == "self"
            and not _is_dunder(target.attr)
        ):
            current_class.add_attribute(
                AttributeMetadata(
                    name=target.attr,
                    visibility=_classify_visibility(target.attr),
                    line_number=line_number,
                    is_class_attribute=False,
                )
            )
        elif (
            self._function_depth == 0
            and isinstance(target, ast.Name)
            and not _is_dunder(target.id)
        ):
            current_class.add_attribute(
                AttributeMetadata(
                    name=target.id,
                    visibility=_classify_visibility(target.id),
                    line_number=line_number,
                    is_class_attribute=True,
                )
            )

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        """Visit an ``except`` clause and record error-handling patterns.

        Args:
            node: AST ``ExceptHandler`` node.
        """
        if node.type is None:
            exception_types: tuple[str, ...] = ()
            is_bare = True
        elif isinstance(node.type, ast.Tuple):
            exception_types = tuple(_resolve_expr_name(elt) for elt in node.type.elts)
            is_bare = False
        else:
            exception_types = (_resolve_expr_name(node.type),)
            is_bare = False

        self._exception_handlers.append(
            ExceptionHandlerMetadata(
                file_path=self._file_path,
                line_number=node.lineno,
                exception_types=exception_types,
                is_bare_except=is_bare,
                is_swallowed=_is_swallowed_body(node.body),
                has_reraise=_contains_raise(node.body),
                enclosing_scope=".".join(self._scope_stack),
            )
        )
        self.generic_visit(node)

    def build_module(self, tree: ast.Module, line_count: int) -> ParsedModule:
        """Traverse the AST module and return an immutable ``ParsedModule``.

        Args:
            tree: Parsed AST module root.
            line_count: Number of source lines in the file.

        Returns:
            Populated ``ParsedModule`` domain object.
        """
        self.visit(tree)
        return ParsedModule(
            file_path=self._file_path,
            module_name=self._module_name,
            has_docstring=ast.get_docstring(tree, clean=False) is not None,
            classes=tuple(self._classes),
            functions=tuple(self._functions),
            exception_handlers=tuple(self._exception_handlers),
            line_count=line_count,
        )


def _derive_module_name(root_path: Path, file_path: Path) -> str:
    """Compute a dotted Python module name relative to ``root_path``."""
    try:
        relative = file_path.resolve().relative_to(root_path.resolve())
    except ValueError:
        relative = Path(file_path.name)

    parts = list(relative.parts)
    if parts and parts[-1] == "__init__.py":
        parts = parts[:-1]
    elif parts:
        parts[-1] = parts[-1].removesuffix(".py")

    return ".".join(part for part in parts if part) or file_path.stem


def parse_project(root_path: Path, files: list[Path]) -> CodebaseProject:
    """Statically parse all discovered Python files into a ``CodebaseProject``.

    Syntax and encoding failures on individual files are wrapped in
    ``ModuleParseError`` and recorded non-fatally so auditing continues.

    Args:
        root_path: Root directory of the target project.
        files: List of ``.py`` file paths to parse.

    Returns:
        Populated ``CodebaseProject`` containing parsed modules and parse errors.
    """
    project = CodebaseProject(root_path)

    for file_path in files:
        resolved = file_path.resolve()
        try:
            source_text = resolved.read_text(encoding="utf-8")
            tree = ast.parse(source_text, filename=str(resolved))
        except SyntaxError as exc:
            reason = exc.msg or "Invalid Python syntax"
            project.record_parse_error(
                ModuleParseError(str(resolved), exc.lineno, reason)
            )
            continue
        except (UnicodeDecodeError, OSError) as exc:
            project.record_parse_error(
                ModuleParseError(str(resolved), None, str(exc))
            )
            continue

        module_name = _derive_module_name(project.root_path, resolved)
        line_count = len(source_text.splitlines())
        visitor = ASTCodebaseVisitor(str(resolved), module_name)
        project.add_module(visitor.build_module(tree, line_count))

    return project
