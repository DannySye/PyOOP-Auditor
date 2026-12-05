"""AST-derived structural metadata models for analyzed Python codebases.

Every model class encapsulates its state behind private attributes and exposes
read-only properties and JSON serialization helpers.
"""

from __future__ import annotations

from typing import Any


class AttributeMetadata:
    """Represents a class or instance attribute discovered in AST analysis."""

    _VALID_VISIBILITIES = frozenset({"public", "protected", "private"})

    def __init__(
        self,
        name: str,
        visibility: str,
        line_number: int,
        is_class_attribute: bool = False,
    ) -> None:
        """Initialize attribute metadata.

        Args:
            name: Attribute identifier (e.g., ``_balance``).
            visibility: One of ``"public"``, ``"protected"``, or ``"private"``.
            line_number: One-based source line where the attribute is assigned.
            is_class_attribute: Whether defined at class body scope rather than ``self``.

        Raises:
            ValueError: If visibility is invalid or line_number is less than 1.
        """
        if visibility not in self._VALID_VISIBILITIES:
            raise ValueError(
                f"Invalid visibility '{visibility}'; expected one of {sorted(self._VALID_VISIBILITIES)}."
            )
        if line_number < 1:
            raise ValueError("line_number must be >= 1.")
        self._name = str(name)
        self._visibility = visibility
        self._line_number = int(line_number)
        self._is_class_attribute = bool(is_class_attribute)

    @property
    def name(self) -> str:
        """Return the attribute name."""
        return self._name

    @property
    def visibility(self) -> str:
        """Return visibility classification (public, protected, or private)."""
        return self._visibility

    @property
    def line_number(self) -> int:
        """Return the one-based source line number."""
        return self._line_number

    @property
    def is_class_attribute(self) -> bool:
        """Return True when defined at class level rather than on ``self``."""
        return self._is_class_attribute

    @property
    def logical_name(self) -> str:
        """Return the attribute name stripped of leading protection underscores."""
        if self._name.startswith("__") and not self._name.endswith("__"):
            return self._name[2:]
        if self._name.startswith("_"):
            return self._name[1:]
        return self._name

    def to_dict(self) -> dict[str, Any]:
        """Serialize attribute metadata to a dictionary.

        Returns:
            Dictionary representation of the attribute.
        """
        return {
            "name": self._name,
            "visibility": self._visibility,
            "line_number": self._line_number,
            "is_class_attribute": self._is_class_attribute,
        }


class MethodMetadata:
    """Represents a method or top-level function extracted from an AST."""

    def __init__(
        self,
        name: str,
        parameters: tuple[str, ...] | list[str] = (),
        defaults_count: int = 0,
        has_varargs: bool = False,
        has_kwargs: bool = False,
        kwonly_count: int = 0,
        decorators: tuple[str, ...] | list[str] = (),
        has_docstring: bool = False,
        line_number: int = 1,
        is_async: bool = False,
    ) -> None:
        """Initialize method or function metadata.

        Args:
            name: Function or method identifier.
            parameters: Ordered positional/regular parameter names (including ``self``/``cls``).
            defaults_count: Number of positional parameters with default values.
            has_varargs: True if ``*args`` is declared.
            has_kwargs: True if ``**kwargs`` is declared.
            kwonly_count: Number of keyword-only arguments.
            decorators: Decorator names applied to the function.
            has_docstring: True if a valid docstring is present.
            line_number: One-based starting line number.
            is_async: True if declared with ``async def``.
        """
        self._name = str(name)
        self._parameters = tuple(str(param) for param in parameters)
        self._defaults_count = max(0, int(defaults_count))
        self._has_varargs = bool(has_varargs)
        self._has_kwargs = bool(has_kwargs)
        self._kwonly_count = max(0, int(kwonly_count))
        self._decorators = tuple(str(dec) for dec in decorators)
        self._has_docstring = bool(has_docstring)
        self._line_number = max(1, int(line_number))
        self._is_async = bool(is_async)

    @property
    def name(self) -> str:
        """Return the method or function name."""
        return self._name

    @property
    def parameters(self) -> tuple[str, ...]:
        """Return immutable tuple of positional parameter names."""
        return self._parameters

    @property
    def defaults_count(self) -> int:
        """Return number of positional parameters with default values."""
        return self._defaults_count

    @property
    def has_varargs(self) -> bool:
        """Return True if ``*args`` is accepted."""
        return self._has_varargs

    @property
    def has_kwargs(self) -> bool:
        """Return True if ``**kwargs`` is accepted."""
        return self._has_kwargs

    @property
    def kwonly_count(self) -> int:
        """Return number of keyword-only parameters."""
        return self._kwonly_count

    @property
    def decorators(self) -> tuple[str, ...]:
        """Return immutable tuple of decorator names."""
        return self._decorators

    @property
    def has_docstring(self) -> bool:
        """Return True if the method has a docstring."""
        return self._has_docstring

    @property
    def line_number(self) -> int:
        """Return the one-based source line number."""
        return self._line_number

    @property
    def is_async(self) -> bool:
        """Return True if defined as an async function."""
        return self._is_async

    @property
    def is_dunder(self) -> bool:
        """Return True if the method is a Python special dunder method."""
        return len(self._name) > 4 and self._name.startswith("__") and self._name.endswith("__")

    @property
    def is_public(self) -> bool:
        """Return True if the method is part of the public interface."""
        return not self._name.startswith("_")

    @property
    def is_property(self) -> bool:
        """Return True if decorated with ``@property``."""
        return any(dec == "property" or dec.endswith(".property") for dec in self._decorators)

    @property
    def is_abstractmethod(self) -> bool:
        """Return True if decorated with ``@abstractmethod``."""
        return any(
            dec == "abstractmethod" or dec.endswith(".abstractmethod")
            for dec in self._decorators
        )

    @property
    def is_staticmethod(self) -> bool:
        """Return True if decorated with ``@staticmethod``."""
        return any(
            dec == "staticmethod" or dec.endswith(".staticmethod")
            for dec in self._decorators
        )

    @property
    def is_classmethod(self) -> bool:
        """Return True if decorated with ``@classmethod``."""
        return any(
            dec == "classmethod" or dec.endswith(".classmethod")
            for dec in self._decorators
        )

    @property
    def effective_parameters(self) -> tuple[str, ...]:
        """Return parameters excluding implicit receiver (``self`` or ``cls``)."""
        if self.is_staticmethod or not self._parameters:
            return self._parameters
        if self._parameters[0] in {"self", "cls"}:
            return self._parameters[1:]
        return self._parameters

    @property
    def min_positional_args(self) -> int:
        """Return minimum required positional arguments excluding ``self``/``cls``."""
        eff_count = len(self.effective_parameters)
        return max(0, eff_count - self._defaults_count)

    @property
    def max_positional_args(self) -> int | None:
        """Return maximum positional arguments excluding ``self``/``cls``, or None if ``*args``."""
        if self._has_varargs:
            return None
        return len(self.effective_parameters)

    def to_dict(self) -> dict[str, Any]:
        """Serialize method metadata to a dictionary.

        Returns:
            Dictionary representation of the method.
        """
        return {
            "name": self._name,
            "parameters": list(self._parameters),
            "defaults_count": self._defaults_count,
            "has_varargs": self._has_varargs,
            "has_kwargs": self._has_kwargs,
            "kwonly_count": self._kwonly_count,
            "decorators": list(self._decorators),
            "has_docstring": self._has_docstring,
            "line_number": self._line_number,
            "is_async": self._is_async,
            "is_property": self.is_property,
            "is_abstractmethod": self.is_abstractmethod,
        }


class ClassMetadata:
    """Represents a Python class definition extracted from an AST."""

    def __init__(
        self,
        name: str,
        module_name: str,
        file_path: str,
        line_number: int,
        base_classes: tuple[str, ...] | list[str] = (),
        methods: tuple[MethodMetadata, ...] | list[MethodMetadata] = (),
        attributes: tuple[AttributeMetadata, ...] | list[AttributeMetadata] = (),
        decorators: tuple[str, ...] | list[str] = (),
        has_docstring: bool = False,
        has_abc_metaclass: bool = False,
    ) -> None:
        """Initialize class metadata.

        Args:
            name: Class identifier.
            module_name: Dotted module name containing the class.
            file_path: Source file path containing the class.
            line_number: One-based line number of the ``class`` statement.
            base_classes: Base class expressions as strings.
            methods: Methods defined directly inside the class body.
            attributes: Attributes assigned inside the class or its methods.
            decorators: Class-level decorators.
            has_docstring: True if the class defines a docstring.
            has_abc_metaclass: True if ``metaclass=ABCMeta`` is specified.
        """
        self._name = str(name)
        self._module_name = str(module_name)
        self._file_path = str(file_path)
        self._line_number = max(1, int(line_number))
        self._base_classes = tuple(str(base) for base in base_classes)
        self._methods = tuple(methods)
        self._attributes = tuple(attributes)
        self._decorators = tuple(str(dec) for dec in decorators)
        self._has_docstring = bool(has_docstring)
        self._has_abc_metaclass = bool(has_abc_metaclass)

    @property
    def name(self) -> str:
        """Return the class name."""
        return self._name

    @property
    def module_name(self) -> str:
        """Return the dotted module name."""
        return self._module_name

    @property
    def file_path(self) -> str:
        """Return the source file path."""
        return self._file_path

    @property
    def line_number(self) -> int:
        """Return the one-based line number of the class definition."""
        return self._line_number

    @property
    def base_classes(self) -> tuple[str, ...]:
        """Return immutable tuple of base class names."""
        return self._base_classes

    @property
    def methods(self) -> tuple[MethodMetadata, ...]:
        """Return immutable tuple of methods defined on the class."""
        return self._methods

    @property
    def attributes(self) -> tuple[AttributeMetadata, ...]:
        """Return immutable tuple of attributes discovered on the class."""
        return self._attributes

    @property
    def decorators(self) -> tuple[str, ...]:
        """Return immutable tuple of class decorators."""
        return self._decorators

    @property
    def has_docstring(self) -> bool:
        """Return True if the class has a docstring."""
        return self._has_docstring

    @property
    def has_abc_metaclass(self) -> bool:
        """Return True if ``metaclass=ABCMeta`` is set."""
        return self._has_abc_metaclass

    @property
    def is_abstract(self) -> bool:
        """Return True if the class inherits from ABC or declares abstract methods."""
        abc_bases = any(
            base == "ABC" or base.endswith(".ABC") or base in {"ABCMeta", "abc.ABCMeta"}
            for base in self._base_classes
        )
        has_abstract_method = any(method.is_abstractmethod for method in self._methods)
        return self._has_abc_metaclass or abc_bases or has_abstract_method

    @property
    def property_names(self) -> frozenset[str]:
        """Return set of method names decorated with ``@property``."""
        return frozenset(method.name for method in self._methods if method.is_property)

    @property
    def property_setter_names(self) -> frozenset[str]:
        """Return set of property names that define a ``@<name>.setter``."""
        setters: set[str] = set()
        for method in self._methods:
            for dec in method.decorators:
                if dec.endswith(".setter"):
                    setters.add(dec.removesuffix(".setter").rsplit(".", maxsplit=1)[-1])
        return frozenset(setters)

    @property
    def public_methods(self) -> tuple[MethodMetadata, ...]:
        """Return tuple of public methods defined on the class."""
        return tuple(method for method in self._methods if method.is_public)

    @property
    def abstract_method_names(self) -> frozenset[str]:
        """Return set of abstract method names declared on this class."""
        return frozenset(method.name for method in self._methods if method.is_abstractmethod)

    def get_method(self, name: str) -> MethodMetadata | None:
        """Look up a method by name on this class.

        Args:
            name: Method identifier to search for.

        Returns:
            Matching ``MethodMetadata`` if present, otherwise ``None``.
        """
        for method in self._methods:
            if method.name == name:
                return method
        return None

    def to_dict(self) -> dict[str, Any]:
        """Serialize class metadata to a dictionary.

        Returns:
            Dictionary representation of the class.
        """
        return {
            "name": self._name,
            "module_name": self._module_name,
            "file_path": self._file_path,
            "line_number": self._line_number,
            "base_classes": list(self._base_classes),
            "methods": [method.to_dict() for method in self._methods],
            "attributes": [attr.to_dict() for attr in self._attributes],
            "decorators": list(self._decorators),
            "has_docstring": self._has_docstring,
            "is_abstract": self.is_abstract,
        }


class ExceptionHandlerMetadata:
    """Represents a ``try/except`` handler block discovered in an AST."""

    def __init__(
        self,
        file_path: str,
        line_number: int,
        exception_types: tuple[str, ...] | list[str] = (),
        is_bare_except: bool = False,
        is_swallowed: bool = False,
        has_reraise: bool = False,
        enclosing_scope: str = "<module>",
    ) -> None:
        """Initialize exception handler metadata.

        Args:
            file_path: Path to the source file containing the handler.
            line_number: One-based line number of the ``except`` clause.
            exception_types: Exception class names caught by the handler.
            is_bare_except: True if written as bare ``except:``.
            is_swallowed: True if body consists solely of ``pass`` or ``...``.
            has_reraise: True if the handler body contains a ``raise`` statement.
            enclosing_scope: Qualified name of the enclosing function/class/module.
        """
        self._file_path = str(file_path)
        self._line_number = max(1, int(line_number))
        self._exception_types = tuple(str(exc) for exc in exception_types)
        self._is_bare_except = bool(is_bare_except)
        self._is_swallowed = bool(is_swallowed)
        self._has_reraise = bool(has_reraise)
        self._enclosing_scope = str(enclosing_scope)

    @property
    def file_path(self) -> str:
        """Return the source file path."""
        return self._file_path

    @property
    def line_number(self) -> int:
        """Return the one-based line number of the handler."""
        return self._line_number

    @property
    def exception_types(self) -> tuple[str, ...]:
        """Return caught exception type names."""
        return self._exception_types

    @property
    def is_bare_except(self) -> bool:
        """Return True if the handler is a bare ``except:``."""
        return self._is_bare_except

    @property
    def is_swallowed(self) -> bool:
        """Return True if the handler silently ignores the exception."""
        return self._is_swallowed

    @property
    def has_reraise(self) -> bool:
        """Return True if the handler re-raises or wraps and raises."""
        return self._has_reraise

    @property
    def enclosing_scope(self) -> str:
        """Return the enclosing scope name."""
        return self._enclosing_scope

    def to_dict(self) -> dict[str, Any]:
        """Serialize exception handler metadata to a dictionary.

        Returns:
            Dictionary representation of the handler.
        """
        return {
            "file_path": self._file_path,
            "line_number": self._line_number,
            "exception_types": list(self._exception_types),
            "is_bare_except": self._is_bare_except,
            "is_swallowed": self._is_swallowed,
            "has_reraise": self._has_reraise,
            "enclosing_scope": self._enclosing_scope,
        }


class ParsedModule:
    """Represents a single parsed Python source module."""

    def __init__(
        self,
        file_path: str,
        module_name: str,
        has_docstring: bool,
        classes: tuple[ClassMetadata, ...] | list[ClassMetadata] = (),
        functions: tuple[MethodMetadata, ...] | list[MethodMetadata] = (),
        exception_handlers: tuple[ExceptionHandlerMetadata, ...] | list[ExceptionHandlerMetadata] = (),
        line_count: int = 0,
    ) -> None:
        """Initialize parsed module metadata.

        Args:
            file_path: Path to the Python source file.
            module_name: Dotted module name relative to project root.
            has_docstring: True if the module begins with a docstring.
            classes: Classes defined inside the module.
            functions: Top-level functions defined inside the module.
            exception_handlers: Exception handlers found across the module.
            line_count: Total line count of the source file.
        """
        self._file_path = str(file_path)
        self._module_name = str(module_name)
        self._has_docstring = bool(has_docstring)
        self._classes = tuple(classes)
        self._functions = tuple(functions)
        self._exception_handlers = tuple(exception_handlers)
        self._line_count = max(0, int(line_count))

    @property
    def file_path(self) -> str:
        """Return the module file path."""
        return self._file_path

    @property
    def module_name(self) -> str:
        """Return the dotted module name."""
        return self._module_name

    @property
    def has_docstring(self) -> bool:
        """Return True if the module defines a docstring."""
        return self._has_docstring

    @property
    def classes(self) -> tuple[ClassMetadata, ...]:
        """Return immutable tuple of classes in this module."""
        return self._classes

    @property
    def functions(self) -> tuple[MethodMetadata, ...]:
        """Return immutable tuple of top-level functions in this module."""
        return self._functions

    @property
    def exception_handlers(self) -> tuple[ExceptionHandlerMetadata, ...]:
        """Return immutable tuple of exception handlers in this module."""
        return self._exception_handlers

    @property
    def line_count(self) -> int:
        """Return total number of lines in the source file."""
        return self._line_count

    def to_dict(self) -> dict[str, Any]:
        """Serialize module metadata to a dictionary.

        Returns:
            Dictionary representation of the parsed module.
        """
        return {
            "file_path": self._file_path,
            "module_name": self._module_name,
            "has_docstring": self._has_docstring,
            "line_count": self._line_count,
            "classes": [cls.to_dict() for cls in self._classes],
            "functions": [func.to_dict() for func in self._functions],
            "exception_handlers": [handler.to_dict() for handler in self._exception_handlers],
        }
