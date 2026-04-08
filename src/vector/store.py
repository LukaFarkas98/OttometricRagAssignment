from __future__ import annotations

import chromadb

from src.config import settings
from src.models import ChunkRecord


class VectorStore:
    def __init__(self, collection_name: str | None = None) -> None:
        settings.vector_dir.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(settings.vector_dir))
        self.collection = self.client.get_or_create_collection(
            name=collection_name or settings.chroma_collection_name
        )

    def upsert_chunks(self, chunks: list[ChunkRecord], embeddings: list[list[float]]) -> int:
        if not chunks:
            return 0
        self.collection.upsert(
            ids=[chunk.chunk_id for chunk in chunks],
            embeddings=embeddings,
            documents=[chunk.text for chunk in chunks],
            metadatas=[
                {
                    "email_id": chunk.email_id,
                    "user_id": chunk.user_id,
                    "section": chunk.section,
                    "source_link": chunk.source_link,
                    "subject": chunk.subject,
                    "timestamp": chunk.timestamp,
                }
                for chunk in chunks
            ],
        )
        return len(chunks)

    def query(self, query_embedding: list[float], user_id: str, top_k: int = 5):
        return self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where={"user_id": user_id},
            include=["metadatas", "documents", "distances"],
        )
