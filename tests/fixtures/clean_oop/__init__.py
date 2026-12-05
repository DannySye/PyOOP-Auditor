"""Clean OOP fixture package demonstrating solid object-oriented principles."""

from .registry import ShapeRegistry
from .shapes import Circle, Rectangle, Shape

__all__ = ["Circle", "Rectangle", "Shape", "ShapeRegistry"]
