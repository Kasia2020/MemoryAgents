# Implementation Plan — Week 2: VectorMemoryStore

## Context

Week 2 of the Master's thesis project comparing three long-term memory implementations for AI agents
(NoMemory, Vector, Graph). Week 1 delivered: project skeleton, MemoryInterface contract, NoMemoryStore
(control baseline), LLMClient, Agent, 5 contract tests, smoke test.

Week 2 deliverable: VectorMemoryStore backed by ChromaDB with Google `gemini-embedding-2` embeddings,
full contract test suite (same 5 test names as NoMemory, different assertions), and an Agent smoke test
on a 3-turn mini-scenario verifying the pipeline recalls stored facts.

---

## Files to create / modify

| Action | Path |
|---|---|
| CREATE | `src/memory_agents/memory/vector_memory.py` |
| CREATE | `tests/test_vector_memory.py` |
| MODIFY | `tests/conftest.py` — add VectorMemoryStore fixture |
| MODIFY | `tests/test_agent_smoke.py` — add vector smoke test |
| MODIFY | `pyproject.toml` — add `chromadb` dependency |

---

## Implementation steps

### 1. `pyproject.toml` — add dependency

Add `chromadb` to `dependencies`. No new dep for embeddings — use existing `requests` (consistent with LLMClient pattern).

### 2. `src/memory_agents/memory/vector_memory.py`

```python
class VectorMemoryStore(MemoryInterface):
    def __init__(self, api_key: str, embedding_model: str, chroma_path: str = ".chroma_db") -> None:
```

**Constructor:**
- `chromadb.PersistentClient(path=chroma_path)` — embedded mode, no Docker
- Creates/gets collection `"memory"` with `cosine` distance metric
- Stores `api_key` and `embedding_model` for embedding calls

**`_embed(text: str) -> list[float]`** — private method:
- POST to `https://generativelanguage.googleapis.com/v1beta/models/{model}:embedContent`
- Returns embedding vector
- Consistent with existing `requests`-based LLMClient pattern

**`store(content, metadata=None) -> str`:**
- Chunk content: split on `\n`, merge chunks up to 500 chars, overlap 50 chars
- Generate one `fact_id` (UUID) per `store()` call
- Each chunk stored as separate ChromaDB doc: `id = f"{fact_id}_{i}"`, `metadata["fact_id"] = fact_id`
- Returns `fact_id`

**`retrieve(query, k=5) -> list[MemoryEntry]`:**
- Embed query
- ChromaDB `query(query_embeddings=..., n_results=k*2)` — fetch extra to allow deduplication
- Deduplicate by `fact_id` (keep highest-scoring chunk per fact)
- Return top `k` as `MemoryEntry(id=fact_id, content=chunk_content, metadata=...)`

**`update(fact_id, new_content) -> None`:**
- Find all ChromaDB doc IDs where `metadata["fact_id"] == fact_id` via `get(where={"fact_id": fact_id})`
- Delete them: `collection.delete(ids=...)`
- Re-store new content under same `fact_id`

**`wipe() -> None`:**
- `client.delete_collection("memory")` then recreate

### 3. `tests/conftest.py` — add fixture

```python
@pytest.fixture
def vector_store(tmp_path):
    settings = Settings()
    return VectorMemoryStore(
        api_key=settings.google_api_key,
        embedding_model=settings.embedding_model,
        chroma_path=str(tmp_path / "chroma"),
    )
```

Uses `tmp_path` — each test gets isolated ChromaDB dir, no test pollution.

### 4. `tests/test_vector_memory.py` — 5 contract tests

Same test names as `test_no_memory.py`, different assertions:

| Test | Assertion |
|---|---|
| `test_store_and_retrieve` | `retrieve("capital of France")` returns ≥1 entry containing the stored fact |
| `test_retrieve_top_k` | store 10 facts; `retrieve(query, k=3)` returns ≤3 entries |
| `test_update` | store fact, update it; `retrieve` returns updated content, not old |
| `test_wipe` | store facts, wipe; `retrieve` returns `[]` |
| `test_empty_retrieve` | `retrieve` on fresh store returns `[]` without error |

All tests marked `@pytest.mark.slow` (require live Google embedding API).

### 5. `tests/test_agent_smoke.py` — vector smoke test

3-turn scenario:

```
turn 1: "Cześć, mam na imię Anna."
turn 2: "Lubię kawę i czekoladę."
turn 3: "Co lubię jeść?"
```

Assert: reply to turn 3 is non-empty string. Marked `@pytest.mark.slow`.

---

## Key design decisions

- **No new dep for embeddings** — reuse `requests` (same pattern as LLMClient), avoid `google-genai` SDK bloat
- **Chunking: 500-char chunks, 50-char overlap** — handles realistic conversation turns without over-engineering
- **`update` uses metadata filter** — ChromaDB `where` clause on `fact_id`; clean without a separate index
- **`tmp_path` fixture** — isolated ChromaDB per test, no cleanup needed
- **All vector tests are `slow`** — they hit the real Google embedding API

---

## Verification

1. `pytest` (no flag) — existing 5 NoMemory tests pass, no regressions
2. `pytest -m slow` — 5 vector contract tests + vector smoke test pass (requires `GOOGLE_API_KEY`)
3. Manual: `python myTest.py` with VectorMemoryStore — agent recalls facts from earlier turns
