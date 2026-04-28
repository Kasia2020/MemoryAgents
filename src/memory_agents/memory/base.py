from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class MemoryEntry:
    id: str
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)


class MemoryInterface(ABC):
    @abstractmethod
    def store(self, content: str, metadata: dict | None = None) -> str:
        """Persist content; return an opaque fact_id."""

    @abstractmethod
    def retrieve(self, query: str, k: int = 5) -> list[MemoryEntry]:
        """Return up to k entries most relevant to query."""

    @abstractmethod
    def update(self, fact_id: str, new_content: str) -> None:
        """Replace stored content for fact_id."""

    @abstractmethod
    def wipe(self) -> None:
        """Delete all stored entries."""
