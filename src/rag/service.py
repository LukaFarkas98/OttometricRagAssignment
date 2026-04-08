from __future__ import annotations

from src.config import settings
from src.eval.metrics import append_metric_row, timed
from src.ingestion.drive_client import DriveClient
from src.ingestion.gmail_client import GmailClient
from src.ingestion.local_loader import load_local_emails
from src.models import EmailRecord, QueryResponse, IngestResponse
from src.rag.chunking import email_to_chunks
from src.rag.generator import LocalGenerator
from src.rag.retriever import Retriever
from src.vector.embeddings import EmbeddingModel
from src.vector.store import VectorStore


class EmailRAGService:
    def __init__(self) -> None:
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        self.embedding_model = EmbeddingModel()
        self.vector_store = VectorStore()
        self.retriever = Retriever(self.embedding_model, self.vector_store)
        self.generator = LocalGenerator()

    def ingest_local(self, user_id: str, folder_path: str | None = None) -> IngestResponse:
        emails = load_local_emails(user_id=user_id, folder_path=folder_path)
        return self._index_emails(emails, source="local")

    def ingest_gmail(self, user_id: str, max_results: int = 1) -> IngestResponse:
        client = GmailClient()
        emails = client.fetch_messages(user_id=user_id, max_results=max_results)
        return self._index_emails(emails, source="gmail")

    def ingest_drive(
        self, user_id: str, folder_id_or_url: str | None = None, max_results: int = 100
    ) -> IngestResponse:
        client = DriveClient()
        emails = client.fetch_files(
            user_id=user_id,
            folder_id_or_url=folder_id_or_url,
            max_results=max_results,
        )
        return self._index_emails(emails, source="drive")

    def _index_emails(self, emails: list[EmailRecord], source : str) -> IngestResponse:
        all_chunks = []
        for email in emails:
            all_chunks.extend(email_to_chunks(email))

        embedding_timer = timed(
            self.embedding_model.encode, [chunk.text for chunk in all_chunks]
        ) if all_chunks else None
        embedding_ms = embedding_timer.elapsed_ms if embedding_timer else 0.0
        embeddings = embedding_timer.result if embedding_timer else []

        #number of chunks inserted
        inserted = self.vector_store.upsert_chunks(all_chunks, embeddings)
        append_metric_row(
            "ingestion_metrics.csv",
            {
                "emails_count": len(emails),
                "chunks_count": len(all_chunks),
                "embedding_ms": round(embedding_ms, 2),
                "embedding_ms_per_doc": round(embedding_ms / max(len(all_chunks), 1), 2),
            },
        )
        return IngestResponse(
            items_ingested=len(emails),
            chunks_indexed=inserted,
            embedding_ms=embedding_ms,
            source=source,
        )

    def query(self, user_id: str, question: str, top_k: int | None = None) -> QueryResponse:
        top_k = top_k or settings.default_top_k
        citations, retrieval_ms = self.retriever.retrieve(
            question=question, user_id=user_id, top_k=top_k
        )
        answer, generation_ms = self.generator.generate(question=question, citations=citations)
        total_ms = retrieval_ms + generation_ms

        append_metric_row(
            "query_metrics.csv",
            {
                "user_id": user_id,
                "question": question,
                "retrieval_ms": round(retrieval_ms, 2),
                "generation_ms": round(generation_ms, 2),
                "total_ms": round(total_ms, 2),
                "citations_count": len(citations),
            },
        )
        return QueryResponse(
            answer=answer,
            citations=citations,
            timing={
                "retrieval_ms": round(retrieval_ms, 2),
                "generation_ms": round(generation_ms, 2),
                "total_ms": round(total_ms, 2),
            },
        )
