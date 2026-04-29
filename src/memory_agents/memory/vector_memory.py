from __future__ import annotations

import sys
import uuid

# Ubuntu 20.04 ships sqlite3 3.31; ChromaDB requires >= 3.35.
# pysqlite3-binary bundles a newer version.
try:
    import pysqlite3
    sys.modules["sqlite3"] = pysqlite3
except ImportError:
    pass

import chromadb
import requests

from .base import MemoryEntry, MemoryInterface


class VectorMemoryStore(MemoryInterface):
    def __init__(self, api_key: str, embedding_model: str, chroma_path: str = ".chroma_db") -> None:
        self._api_key = api_key
        self._embedding_model = embedding_model
        self._client = chromadb.PersistentClient(path=chroma_path)
        self._collection = self._client.get_or_create_collection(
            name="memory",
            metadata={"hnsw:space": "cosine"},
        )

    def _embed(self, text: str) -> list[float]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self._embedding_model}:embedContent"
        response = requests.post(
            url,
            params={"key": self._api_key},
            json={"content": {"parts": [{"text": text}]}},
        )
        response.raise_for_status()
        return response.json()["embedding"]["values"]

    def _chunk(self, content: str, max_chars: int = 500, overlap: int = 50) -> list[str]:
        parts = [p.strip() for p in content.split("\n") if p.strip()]
        chunks: list[str] = []
        current = ""
        for part in parts:
            if len(current) + len(part) + 1 > max_chars and current:
                chunks.append(current)
                current = current[-overlap:] + " " + part if overlap else part
            else:
                current = (current + "\n" + part).strip() if current else part
        if current:
            chunks.append(current)
        return chunks or [content]

    def store(self, content: str, metadata: dict | None = None, _fact_id: str | None = None) -> str:
        fact_id = _fact_id or str(uuid.uuid4())
        chunks = self._chunk(content)
        embeddings = [self._embed(chunk) for chunk in chunks]
        ids = [f"{fact_id}_{i}" for i in range(len(chunks))]
        metas = [{"fact_id": fact_id, **(metadata or {})} for _ in chunks]
        self._collection.add(ids=ids, embeddings=embeddings, documents=chunks, metadatas=metas)
        return fact_id

    def retrieve(self, query: str, k: int = 5) -> list[MemoryEntry]:
        count = self._collection.count()
        if count == 0:
            return []
        n_results = min(k * 2, count)
        query_embedding = self._embed(query)
        results = self._collection.query(query_embeddings=[query_embedding], n_results=n_results)
        seen: dict[str, MemoryEntry] = {}
        for doc_id, doc, meta in zip(
            results["ids"][0], results["documents"][0], results["metadatas"][0]
        ):
            fact_id = meta["fact_id"]
            if fact_id not in seen:
                seen[fact_id] = MemoryEntry(id=fact_id, content=doc, metadata=meta)
            if len(seen) >= k:
                break
        return list(seen.values())

    def update(self, fact_id: str, new_content: str) -> None:
        existing = self._collection.get(where={"fact_id": fact_id})
        if existing["ids"]:
            self._collection.delete(ids=existing["ids"])
        self.store(new_content, _fact_id=fact_id)

    def wipe(self) -> None:
        self._client.delete_collection("memory")
        self._collection = self._client.get_or_create_collection(
            name="memory",
            metadata={"hnsw:space": "cosine"},
        )
