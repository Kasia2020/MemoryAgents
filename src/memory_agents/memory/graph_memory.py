from __future__ import annotations

import asyncio
import threading
import uuid
from datetime import datetime, timezone

from graphiti_core import Graphiti
from graphiti_core.cross_encoder.gemini_reranker_client import GeminiRerankerClient
from graphiti_core.embedder.gemini import GeminiEmbedder, GeminiEmbedderConfig
from graphiti_core.llm_client.gemini_client import GeminiClient, LLMConfig
from graphiti_core.nodes import EpisodeType
from graphiti_core.utils.maintenance.graph_data_operations import clear_data

from .base import MemoryEntry, MemoryInterface


class GraphMemoryStore(MemoryInterface):
    def __init__(
        self,
        api_key: str,
        gemini_model: str,
        embedding_model: str,
        neo4j_uri: str,
        neo4j_user: str,
        neo4j_password: str,
    ) -> None:
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, daemon=True)
        self._thread.start()
        self._graphiti = self._run(
            self._init_graphiti(api_key, gemini_model, embedding_model, neo4j_uri, neo4j_user, neo4j_password)
        )

    def _run(self, coro):
        return asyncio.run_coroutine_threadsafe(coro, self._loop).result()

    async def _init_graphiti(
        self,
        api_key: str,
        gemini_model: str,
        embedding_model: str,
        neo4j_uri: str,
        neo4j_user: str,
        neo4j_password: str,
    ) -> Graphiti:
        graphiti = Graphiti(
            uri=neo4j_uri,
            user=neo4j_user,
            password=neo4j_password,
            llm_client=GeminiClient(config=LLMConfig(api_key=api_key, model=gemini_model)),
            embedder=GeminiEmbedder(
                config=GeminiEmbedderConfig(api_key=api_key, embedding_model=embedding_model),
                batch_size=1,
            ),
            cross_encoder=GeminiRerankerClient(config=LLMConfig(api_key=api_key, model=gemini_model)),
        )
        await graphiti.build_indices_and_constraints()
        return graphiti

    def store(self, content: str, metadata: dict | None = None, _fact_id: str | None = None) -> str:
        fact_id = _fact_id or str(uuid.uuid4())
        self._run(
            self._graphiti.add_episode(
                name=fact_id,
                episode_body=content,
                source=EpisodeType.text,
                source_description="conversation",
                reference_time=datetime.now(timezone.utc),
                group_id=fact_id,
            )
        )
        return fact_id

    def retrieve(self, query: str, k: int = 5) -> list[MemoryEntry]:
        results = self._run(self._graphiti.search(query, num_results=k))
        if not results:
            return []
        return [MemoryEntry(id=str(edge.uuid), content=edge.fact, metadata={}) for edge in results]

    def update(self, fact_id: str, new_content: str) -> None:
        self._run(clear_data(self._graphiti.driver, group_ids=[fact_id]))
        self.store(new_content, _fact_id=fact_id)

    def wipe(self) -> None:
        self._run(clear_data(self._graphiti.driver))
