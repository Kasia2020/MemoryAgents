# Implementation Plan — Week 3: GraphMemoryStore

## Context

Week 3 of the Master's thesis project comparing three long-term memory implementations for AI agents
(NoMemory, Vector, Graph). Weeks 1–2 delivered: project skeleton, MemoryInterface contract,
NoMemoryStore (control baseline), VectorMemoryStore (ChromaDB + gemini-embedding-2), 10 contract
tests, 2 smoke tests.

Week 3 deliverable: GraphMemoryStore backed by Graphiti (Zep AI) + Neo4j Community Edition,
full 5-test contract suite, agent smoke test, and all 3 backends passing the same smoke test.

**Critical design constraint:** Graphiti is fully async (all methods require `await`), but
MemoryInterface is synchronous. Bridge: dedicated background thread with a persistent event loop —
no changes to existing interface or Agent code.

---

## Files to create / modify

| Action | Path |
|---|---|
| CREATE | `src/memory_agents/memory/graph_memory.py` |
| CREATE | `docker-compose.yml` — Neo4j 5 service |
| CREATE | `tests/test_graph_memory.py` |
| MODIFY | `tests/conftest.py` — add `graph_store` fixture |
| MODIFY | `tests/test_agent_smoke.py` — add graph smoke test |
| MODIFY | `src/memory_agents/config.py` — add neo4j settings |
| MODIFY | `pyproject.toml` — add `graphiti-core[google-genai]` dependency |
| MODIFY | `myTest.py` — add GraphMemoryStore 3-turn scenario |

---

## Implementation steps

### 1. `docker-compose.yml` — Neo4j service

```yaml
services:
  neo4j:
    image: neo4j:5
    ports:
      - "7474:7474"
      - "7687:7687"
    environment:
      NEO4J_AUTH: neo4j/password
    volumes:
      - neo4j_data:/data

volumes:
  neo4j_data:
```

Start with: `docker compose up -d`

### 2. `pyproject.toml` — add dependency

Add `graphiti-core[google-genai]` to `dependencies`. This brings in `google-genai` SDK (required
by Graphiti's GeminiClient internally — not used directly in our code).

### 3. `src/memory_agents/config.py` — add Neo4j settings

Add three fields with defaults (so existing tests don't break):

```python
neo4j_uri: str = "bolt://localhost:7687"
neo4j_user: str = "neo4j"
neo4j_password: str = "password"
```

### 4. `src/memory_agents/memory/graph_memory.py`

```python
class GraphMemoryStore(MemoryInterface):
    def __init__(self, api_key: str, gemini_model: str, embedding_model: str,
                 neo4j_uri: str, neo4j_user: str, neo4j_password: str) -> None:
```

**Async bridge** — runs once in constructor:
```python
self._loop = asyncio.new_event_loop()
self._thread = threading.Thread(target=self._loop.run_forever, daemon=True)
self._thread.start()
self._graphiti = self._run(self._init_graphiti(...))
```

`_run(coro)` helper: `asyncio.run_coroutine_threadsafe(coro, self._loop).result()`

**`_init_graphiti()` async method:**
```python
from graphiti_core import Graphiti
from graphiti_core.llm_client.gemini_client import GeminiClient, LLMConfig
from graphiti_core.embedder.gemini import GeminiEmbedder, GeminiEmbedderConfig

graphiti = Graphiti(
    neo4j_uri=neo4j_uri, neo4j_user=neo4j_user, neo4j_password=neo4j_password,
    llm_client=GeminiClient(config=LLMConfig(api_key=api_key, model=gemini_model)),
    embedder=GeminiEmbedder(config=GeminiEmbedderConfig(api_key=api_key, embedding_model=embedding_model)),
)
await graphiti.build_indices_and_constraints()
return graphiti
```

**`store(content, metadata=None, _fact_id=None) -> str`:**
- `fact_id = _fact_id or str(uuid.uuid4())`
- `await graphiti.add_episode(name=fact_id, episode_body=content, source=EpisodeType.text, source_description="conversation", reference_time=datetime.now(timezone.utc), group_id=fact_id)`
- Returns `fact_id`
- `group_id=fact_id` enables per-fact deletion in `update()`

**`retrieve(query, k=5) -> list[MemoryEntry]`:**
- `results = await graphiti.search(query, num_results=k)`
- Map each `EntityEdge` → `MemoryEntry(id=str(edge.uuid), content=edge.fact, metadata={})`
- Return `[]` if results is empty

**`update(fact_id, new_content) -> None`:**
- `await clear_data(graphiti.driver, group_ids=[fact_id])`
- `self.store(new_content, _fact_id=fact_id)` — re-add under same group_id

**`wipe() -> None`:**
- `await clear_data(graphiti.driver)` — removes all nodes/edges

Imports needed: `asyncio`, `threading`, `uuid`, `datetime.datetime`, `datetime.timezone`,
`graphiti_core.Graphiti`, `graphiti_core.nodes.EpisodeType`,
`graphiti_core.utils.maintenance.graph_data_operations.clear_data`

### 5. `tests/conftest.py` — add fixture

```python
@pytest.fixture
def graph_store():
    settings = Settings()
    store = GraphMemoryStore(
        api_key=settings.google_api_key,
        gemini_model=settings.gemini_model,
        embedding_model=settings.embedding_model,
        neo4j_uri=settings.neo4j_uri,
        neo4j_user=settings.neo4j_user,
        neo4j_password=settings.neo4j_password,
    )
    yield store
    store.wipe()  # clean Neo4j between tests (shared persistent service, not tmp_path)
```

### 6. `tests/test_graph_memory.py` — 5 contract tests

Same test names and assertion style as `test_vector_memory.py`, all marked `@pytest.mark.slow`:

| Test | Assertion |
|---|---|
| `test_store_and_retrieve` | `retrieve("capital of France")` returns ≥1 entry; content mentions Paris or France |
| `test_retrieve_top_k` | store 10 facts; `retrieve(query, k=3)` returns ≤3 entries |
| `test_update` | store fact, update it; `retrieve` returns updated content, not old |
| `test_wipe` | store facts, wipe; `retrieve` returns `[]` |
| `test_empty_retrieve` | `retrieve` on fresh store returns `[]` without error |

All tests marked `@pytest.mark.slow` (require live Google API + Neo4j running).

### 7. `tests/test_agent_smoke.py` — graph smoke test

Same 3-turn scenario as vector smoke test. Marked `@pytest.mark.slow`.
Assert: reply is non-empty string.

### 8. `myTest.py` — add GraphMemoryStore scenario

Third block after the existing NoMemory and Vector blocks — same 3-turn scenario.

---

## Key design decisions

- **Dedicated thread + persistent event loop** — bridges Graphiti's async API to sync MemoryInterface without modifying any existing code
- **`group_id = fact_id`** — each `store()` call tags its Neo4j episode with a unique group_id, enabling `update()` to delete and re-add just that fact
- **`yield` + `wipe()` in fixture** — Neo4j is a shared persistent service (unlike ChromaDB's `tmp_path`); fixture teardown prevents test pollution
- **`graphiti-core[google-genai]`** — Graphiti's GeminiClient requires `google-genai` SDK internally; this is the only place in the project it enters, not used directly in our code
- **No cross-encoder** — omitting `GeminiRerankerClient` for simplicity; Graphiti uses its default reranker

---

## Prerequisites

Before running graph tests:
```bash
docker compose up -d   # start Neo4j
# wait ~15s for Neo4j to initialize, then:
pytest -m slow -k graph
```

---

## Verification

1. `pytest` (no flag) — all 5 NoMemory tests pass, no regressions
2. `pytest -m slow -k "not graph"` — 6 vector tests pass (requires `GOOGLE_API_KEY`)
3. `pytest -m slow` — all 11 slow tests pass (requires `GOOGLE_API_KEY` + Neo4j running)
4. Manual: `python myTest.py` — all 3 agents respond; graph agent recalls facts from earlier turns
