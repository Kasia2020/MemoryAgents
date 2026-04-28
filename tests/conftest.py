import pytest
from memory_agents.memory.no_memory import NoMemoryStore


@pytest.fixture
def store() -> NoMemoryStore:
    return NoMemoryStore()
