from .llm_client import LLMClient
from .memory.base import MemoryInterface
from . import prompt_manager


class Agent:
    def __init__(self, llm: LLMClient, memory: MemoryInterface) -> None:
        self._llm = llm
        self._memory = memory

    def chat(self, user_message: str) -> str:
        context = self._memory.retrieve(user_message)
        system = prompt_manager.format_context(context)
        response = self._llm.generate(
            system=system,
            turns=[{"role": "user", "content": user_message}],
        )
        self._memory.store(f"User: {user_message}\nAssistant: {response}")
        return response
