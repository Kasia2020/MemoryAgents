import pytest
from memory_agents.config import Settings
from memory_agents.llm_client import LLMClient
from memory_agents.memory.no_memory import NoMemoryStore
from memory_agents.agent import Agent


if __name__ == '__main__':
    settings = Settings()
    agent = Agent(llm=LLMClient(settings), memory=NoMemoryStore())
    agent.chat("Cześć, mam na imię Anna.")
    reply = agent.chat("Jak mam na imię?")
    print(reply)
