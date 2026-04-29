from memory_agents.config import Settings
from memory_agents.llm_client import LLMClient
from memory_agents.memory.no_memory import NoMemoryStore
from memory_agents.agent import Agent
from memory_agents.memory.vector_memory import VectorMemoryStore
from memory_agents.memory.graph_memory import GraphMemoryStore


if __name__ == '__main__':
    settings = Settings()
    agent = Agent(llm=LLMClient(settings), memory=NoMemoryStore())
    agent.chat("Cześć, mam na imię Anna.")
    reply = agent.chat("Co jest stolicą Polski?")
    print(reply)

    settings = Settings()
    memory = VectorMemoryStore(
        api_key=settings.google_api_key,
        embedding_model=settings.embedding_model,
        chroma_path=".chroma_db",
    )
    agent = Agent(llm=LLMClient(settings), memory=memory)
    agent.chat("Cześć, mam na imię Anna.")
    agent.chat("Lubię kawę i czekoladę.")
    reply = agent.chat("Co lubię jeść?")
    agent.chat("Lubię na śniadanie kanapki.")
    agent.chat("Nie lubię czekolady.")
    agent.chat("Nie lubię marchewki.")
    reply = agent.chat("Co lubię jeść?")
    print(reply)

    settings = Settings()
    memory = GraphMemoryStore(
        api_key=settings.google_api_key,
        gemini_model=settings.gemini_model,
        embedding_model=settings.embedding_model,
        neo4j_uri=settings.neo4j_uri,
        neo4j_user=settings.neo4j_user,
        neo4j_password=settings.neo4j_password,
    )
    memory.wipe()
    agent = Agent(llm=LLMClient(settings), memory=memory)
    agent.chat("Cześć, mam na imię Anna.")
    agent.chat("Lubię kawę i czekoladę.")
    reply = agent.chat("Co lubię jeść?")
    print(reply)