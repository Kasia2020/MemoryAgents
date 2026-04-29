import pytest
from memory_agents.config import Settings
from memory_agents.memory.graph_memory import GraphMemoryStore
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


@pytest.fixture
def graph_store() -> GraphMemoryStore:
    settings = Settings()
    store = GraphMemoryStore(
        api_key=settings.google_api_key,
        gemini_model=settings.gemini_model,
        embedding_model=settings.embedding_model,
        neo4j_uri=settings.neo4j_uri,
        neo4j_user=settings.neo4j_user,
        neo4j_password=settings.neo4j_password,
    )
    store.wipe()
    yield store
    store.wipe()
