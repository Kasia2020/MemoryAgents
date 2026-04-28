from memory_agents.memory.no_memory import NoMemoryStore


def test_store_and_retrieve(store: NoMemoryStore) -> None:
    fact_id = store.store("Paris is the capital of France.")
    assert isinstance(fact_id, str) and fact_id
    assert store.retrieve("capital of France") == []


def test_retrieve_top_k(store: NoMemoryStore) -> None:
    for i in range(10):
        store.store(f"fact {i}")
    assert store.retrieve("fact", k=3) == []


def test_update(store: NoMemoryStore) -> None:
    fact_id = store.store("old content")
    store.update(fact_id, "new content")  # should not raise
    store.update("nonexistent-id", "whatever")  # should not raise


def test_wipe(store: NoMemoryStore) -> None:
    store.store("something")
    store.wipe()
    assert store.retrieve("something") == []
    store.wipe()  # idempotent — should not raise


def test_empty_retrieve(store: NoMemoryStore) -> None:
    assert store.retrieve("anything") == []
