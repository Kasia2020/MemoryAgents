from __future__ import annotations

from .memory.base import MemoryEntry

SYSTEM_PROMPT = (
    "You are a helpful assistant. Answer concisely and accurately. "
    "If relevant context is provided below, use it to inform your response."
)


def format_context(entries: list[MemoryEntry]) -> str:
    if not entries:
        return SYSTEM_PROMPT
    context_block = "\n".join(f"- {e.content}" for e in entries)
    return f"{SYSTEM_PROMPT}\n\n## Context from memory\n{context_block}"
