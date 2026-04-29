import pytest
from memory_agents.memory.vector_memory import VectorMemoryStore


@pytest.mark.slow
def test_store_and_retrieve(vector_store: VectorMemoryStore) -> None:
    vector_store.store("Paris is the capital of France.")
    results = vector_store.retrieve("capital of France")
    assert len(results) >= 1
    assert any("Paris" in e.content or "France" in e.content for e in results)


@pytest.mark.slow
def test_retrieve_top_k(vector_store: VectorMemoryStore) -> None:
    for i in range(10):
        vector_store.store(f"Fact number {i}: the sky is blue.")
    results = vector_store.retrieve("sky", k=3)
    assert len(results) <= 3


@pytest.mark.slow
def test_update(vector_store: VectorMemoryStore) -> None:
    fact_id = vector_store.store("Anna lives in Warsaw.")
    vector_store.update(fact_id, "Anna lives in Krakow.")
    results = vector_store.retrieve("Where does Anna live?")
    contents = " ".join(e.content for e in results)
    assert "Krakow" in contents
    assert "Warsaw" not in contents


@pytest.mark.slow
def test_wipe(vector_store: VectorMemoryStore) -> None:
    vector_store.store("Something to forget.")
    vector_store.wipe()
    assert vector_store.retrieve("something") == []
    vector_store.wipe()  # idempotent


@pytest.mark.slow
def test_empty_retrieve(vector_store: VectorMemoryStore) -> None:
    assert vector_store.retrieve("anything") == []
