"""Registry component storing and summarizing polymorphic Shape objects."""

from __future__ import annotations

from .shapes import Shape, ShapeError


class ShapeRegistry:
    """Encapsulated collection manager for ``Shape`` instances."""

    def __init__(self) -> None:
        """Initialize an empty shape registry."""
        self._items: list[Shape] = []

    @property
    def items(self) -> tuple[Shape, ...]:
        """Return an immutable snapshot of registered shapes."""
        return tuple(self._items)

    def register(self, shape: Shape) -> None:
        """Register a validated ``Shape`` instance."""
        if not isinstance(shape, Shape):
            raise ShapeError("Only Shape subclasses may be registered.")
        self._items.append(shape)

    def total_area(self) -> float:
        """Compute total combined area across all registered shapes."""
        try:
            return sum(shape.area() for shape in self._items)
        except TypeError as exc:
            raise ShapeError(f"Failed to sum areas: {exc}") from exc
