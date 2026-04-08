from __future__ import annotations

from src.eval.metrics import timed
from src.models import Citation
from src.vector.embeddings import EmbeddingModel
from src.vector.store import VectorStore


class Retriever:
    def __init__(self, embedding_model: EmbeddingModel, vector_store: VectorStore) -> None:
        self.embedding_model = embedding_model
        self.vector_store = vector_store

    def retrieve(self, question: str, user_id: str, top_k: int = 5) -> tuple[list[Citation], float]:
        embed_timer = timed(self.embedding_model.encode, [question])
        query_vector = embed_timer.result[0]
        query_timer = timed(self.vector_store.query, query_vector, user_id, top_k)
        raw = query_timer.result

        docs = raw.get("documents", [[]])[0]
        metas = raw.get("metadatas", [[]])[0]
        citations: list[Citation] = []
        for doc, meta in zip(docs, metas):
            citations.append(
                Citation(
                    email_id=meta.get("email_id", ""),
                    subject=meta.get("subject", ""),
                    source_link=meta.get("source_link", ""),
                    snippet=(doc or "")[:280],
                )
            )
        return citations, query_timer.elapsed_ms
