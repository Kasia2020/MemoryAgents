import pytest
from memory_agents.memory.graph_memory import GraphMemoryStore


@pytest.mark.slow
def test_store_and_retrieve(graph_store: GraphMemoryStore) -> None:
    graph_store.store("Paris is the capital of France.")
    results = graph_store.retrieve("capital of France")
    assert len(results) >= 1
    assert any("Paris" in e.content or "France" in e.content for e in results)


@pytest.mark.slow
def test_retrieve_top_k(graph_store: GraphMemoryStore) -> None:
    for i in range(10):
        graph_store.store(f"Fact number {i}: the sky is blue.")
    results = graph_store.retrieve("sky", k=3)
    assert len(results) <= 3


@pytest.mark.slow
def test_update(graph_store: GraphMemoryStore) -> None:
    fact_id = graph_store.store("Anna lives in Warsaw.")
    graph_store.update(fact_id, "Anna lives in Krakow.")
    results = graph_store.retrieve("Where does Anna live?")
    contents = " ".join(e.content for e in results)
    assert "Krakow" in contents
    assert "Warsaw" not in contents


@pytest.mark.slow
def test_wipe(graph_store: GraphMemoryStore) -> None:
    graph_store.store("Something to forget.")
    graph_store.wipe()
    assert graph_store.retrieve("something") == []
    graph_store.wipe()  # idempotent


@pytest.mark.slow
def test_empty_retrieve(graph_store: GraphMemoryStore) -> None:
    assert graph_store.retrieve("anything") == []
