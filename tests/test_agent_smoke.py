import pytest
from memory_agents.config import Settings
from memory_agents.llm_client import LLMClient
from memory_agents.memory.no_memory import NoMemoryStore
from memory_agents.agent import Agent


@pytest.mark.slow
def test_agent_smoke_no_memory() -> None:
    settings = Settings()
    agent = Agent(llm=LLMClient(settings), memory=NoMemoryStore())
    agent.chat("Cześć, mam na imię Anna.")
    reply = agent.chat("Jak mam na imię?")
    assert isinstance(reply, str) and len(reply) > 0
