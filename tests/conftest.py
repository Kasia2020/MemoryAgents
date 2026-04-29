import pytest
from memory_agents.config import Settings
from memory_agents.memory.no_memory import NoMemoryStore
from memory_agents.memory.vector_memory import VectorMemoryStore


@pytest.fixture
def store() -> NoMemoryStore:
    return NoMemoryStore()


@pytest.fixture
def vector_store(tmp_path) -> VectorMemoryStore:
    settings = Settings()
    return VectorMemoryStore(
        api_key=settings.google_api_key,
        embedding_model=settings.embedding_model,
        chroma_path=str(tmp_path / "chroma"),
    )
