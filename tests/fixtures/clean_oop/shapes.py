"""Geometric shape hierarchy exemplifying abstraction, encapsulation, and polymorphism."""

from __future__ import annotations

import math
from abc import ABC, abstractmethod


class ShapeError(ValueError):
    """Raised when invalid geometric dimensions are supplied."""


class Shape(ABC):
    """Abstract base class defining the contract for 2D geometric shapes."""

    def __init__(self, label: str) -> None:
        """Initialize a named shape."""
        if not label.strip():
            raise ShapeError("Shape label must not be empty.")
        self._label = label.strip()

    @property
    def label(self) -> str:
        """Return the shape display label."""
        return self._label

    @abstractmethod
    def area(self) -> float:
        """Compute the surface area of the shape."""

    @abstractmethod
    def scale(self, factor: float) -> None:
        """Scale the shape dimensions by a positive factor."""


class Circle(Shape):
    """Encapsulated circle implementation."""

    def __init__(self, radius: float, label: str = "circle") -> None:
        """Initialize a circle with a validated positive radius."""
        super().__init__(label)
        if radius <= 0:
            raise ShapeError("Radius must be positive.")
        self._radius = float(radius)

    @property
    def radius(self) -> float:
        """Return the circle radius."""
        return self._radius

    def area(self) -> float:
        """Return the circle area."""
        return math.pi * (self._radius ** 2)

    def scale(self, factor: float) -> None:
        """Scale radius by a positive factor."""
        if factor <= 0:
            raise ShapeError("Scale factor must be positive.")
        self._radius *= factor


class Rectangle(Shape):
    """Encapsulated rectangle implementation."""

    def __init__(self, width: float, height: float, label: str = "rectangle") -> None:
        """Initialize a rectangle with validated dimensions."""
        super().__init__(label)
        if width <= 0 or height <= 0:
            raise ShapeError("Width and height must be positive.")
        self._width = float(width)
        self._height = float(height)

    @property
    def width(self) -> float:
        """Return the rectangle width."""
        return self._width

    @property
    def height(self) -> float:
        """Return the rectangle height."""
        return self._height

    def area(self) -> float:
        """Return the rectangle area."""
        return self._width * self._height

    def scale(self, factor: float) -> None:
        """Scale both dimensions by a positive factor."""
        if factor <= 0:
            raise ShapeError("Scale factor must be positive.")
        self._width *= factor
        self._height *= factor
