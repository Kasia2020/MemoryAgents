from __future__ import annotations

import uuid

from .base import MemoryEntry, MemoryInterface


class NoMemoryStore(MemoryInterface):
    def store(self, content: str, metadata: dict | None = None) -> str:
        return str(uuid.uuid4())

    def retrieve(self, query: str, k: int = 5) -> list[MemoryEntry]:
        return []

    def update(self, fact_id: str, new_content: str) -> None:
        pass

    def wipe(self) -> None:
        pass
