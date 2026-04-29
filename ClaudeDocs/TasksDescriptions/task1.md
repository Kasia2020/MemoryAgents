# Implementation Plan — Week 1: Project Skeleton + NoMemoryStore

## Context

This is the first week of a Master's thesis project comparing three long-term memory implementations
for AI agents (NoMemory, Vector, Graph). The research question is: how does memory representation
affect response quality in conflicting-fact, temporal-update, and long-horizon scenarios?

Week 1 deliverable: a working project skeleton with Gemini API integration, abstract MemoryInterface,
NoMemoryStore backend (fully unit-tested), and a smoke test proving the agent pipeline connects end-to-end.
All three backends will later share the same interface, so the abstractions established here are load-bearing.

---

## Directory structure

```
MemoryAgents/
├── pyproject.toml
├── .env.example
├── .gitignore
├── docker-compose.yml          # Neo4j stub for week 3
├── src/
│   └── memory_agents/
│       ├── __init__.py
│       ├── config.py           # pydantic-settings: GOOGLE_API_KEY, log level, etc.
│       ├── llm_client.py       # thin wrapper over Gemini REST API (requests)
│       ├── prompt_manager.py   # system/retrieval/extraction prompts (centralised)
│       ├── agent.py            # Agent: ties LLMClient + MemoryStore into a turn
│       └── memory/
│           ├── __init__.py
│           ├── base.py         # MemoryInterface (ABC) + MemoryEntry dataclass
│           └── no_memory.py    # NoMemoryStore
└── tests/
    ├── __init__.py
    ├── conftest.py             # shared fixtures (NoMemoryStore instance, Agent instance)
    ├── test_no_memory.py       # 5 contract tests
    └── test_agent_smoke.py     # test_agent_smoke (live Gemini call, marked slow)
```

---

## Files to create

### `pyproject.toml`

`uv` project, Python 3.11+. Dependencies:

```
requests            # HTTP calls to Gemini REST API
pydantic-settings   # typed config from .env
loguru              # logging
tenacity            # exponential backoff (needed week 4, install now)
pytest
pytest-asyncio
python-dotenv
```

### `src/memory_agents/memory/base.py`

```python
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
```

### `src/memory_agents/memory/no_memory.py`

```python
import uuid
from .base import MemoryInterface, MemoryEntry

class NoMemoryStore(MemoryInterface):
    def store(self, content, metadata=None) -> str:
        return str(uuid.uuid4())   # id discarded

    def retrieve(self, query, k=5) -> list[MemoryEntry]:
        return []

    def update(self, fact_id, new_content) -> None:
        pass

    def wipe(self) -> None:
        pass
```

### `src/memory_agents/config.py`

pydantic-settings `Settings` reading from `.env`:
- `google_api_key: str`
- `gemini_model: str = "gemini-2.5-flash"`
- `embedding_model: str = "text-embedding-004"`
- `log_level: str = "INFO"`

### `src/memory_agents/llm_client.py`

Thin wrapper over Gemini REST API (`requests`):
- `__init__(self, settings: Settings)` — stores api_key and model name
- `generate(self, system: str, turns: list[dict]) -> str` — returns text response
- Exponential backoff on HTTP 429 via `tenacity`
- Logs token usage via loguru on each call

### `src/memory_agents/prompt_manager.py`

Single source of truth for all prompts (keeps them identical across backends):
- `SYSTEM_PROMPT` — base system prompt for the conversational agent
- `format_context(entries: list[MemoryEntry]) -> str` — formats retrieved memory as text block

### `src/memory_agents/agent.py`

```python
class Agent:
    def __init__(self, llm: LLMClient, memory: MemoryInterface, prompts: PromptManager): ...

    def chat(self, user_message: str) -> str:
        context = self.memory.retrieve(user_message)
        prompt = self.prompts.format_context(context)
        response = self.llm.generate(system=prompt, turns=[{"role": "user", "content": user_message}])
        self.memory.store(f"User: {user_message}\nAssistant: {response}")
        return response
```

---

## Unit tests (`tests/test_no_memory.py`)

Five contract tests (same names will be reused for Vector and Graph backends):

| Test | What it checks |
|---|---|
| `test_store_and_retrieve` | store() returns a string id; retrieve() returns [] (NoMemory discards) |
| `test_retrieve_top_k` | store N items; retrieve(query, k) returns [] and never raises |
| `test_update` | update() on any id (incl. unknown) completes without error |
| `test_wipe` | wipe() on populated or empty store completes without error; retrieve returns [] |
| `test_empty_retrieve` | retrieve on brand-new store returns [] without error |

> Note: For NoMemory the assertion on retrieve is always `== []`. For Vector/Graph the same test names
> will assert actual content recall. This is intentional — the *interface* is identical, the *expected
> behaviour* differs by design.

### Smoke test (`tests/test_agent_smoke.py`)

```python
@pytest.mark.slow   # skipped in CI unless --slow flag; requires live GOOGLE_API_KEY
def test_agent_smoke_no_memory():
    agent = Agent(llm=LLMClient(settings), memory=NoMemoryStore(), prompts=PromptManager())
    agent.chat("Cześć, mam na imię Anna.")
    reply = agent.chat("Jak mam na imię?")
    # NoMemory: agent won't remember — just check it returns a non-empty string
    assert isinstance(reply, str) and len(reply) > 0
```

---

## Implementation order

1. `pyproject.toml` + `.env.example` + `.gitignore` — skeleton compiles
2. `config.py` — settings load from `.env`
3. `memory/base.py` — interface defined
4. `memory/no_memory.py` — first backend
5. `llm_client.py` — Gemini call works
6. `prompt_manager.py` — prompts centralised
7. `agent.py` — pipeline connects
8. `tests/test_no_memory.py` — 5 contract tests pass (`pytest -k "not slow"`)
9. `tests/test_agent_smoke.py` — smoke test passes with live API key

---

## Verification

- `pytest tests/test_no_memory.py` — all 5 pass, no live API needed
- `pytest --slow` — smoke test passes (requires `GOOGLE_API_KEY` in `.env`)
- Manual check: `.venv/bin/python -c "from memory_agents.memory.no_memory import NoMemoryStore; print('ok')"` succeeds
