"""Valid module accompanying a broken sibling file."""

from __future__ import annotations


class HealthyService:
    """Well-encapsulated service class."""

    def __init__(self, name: str) -> None:
        """Initialize the service."""
        self._name = name

    @property
    def name(self) -> str:
        """Return the service name."""
        return self._name
