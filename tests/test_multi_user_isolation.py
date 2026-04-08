from src.rag.service import EmailRAGService


class FakeEmbeddingModel:
    def encode(self, texts):
        # Deterministic tiny vectors for tests.
        return [[float(len(t) % 7), 0.1, 0.2] for t in texts]


class FakeGenerator:
    def generate(self, question, citations):
        subjects = ", ".join(c.subject for c in citations)
        return f"From: {subjects}", 1.0


def test_cross_user_queries_are_isolated():
    service = EmailRAGService()
    service.embedding_model = FakeEmbeddingModel()
    service.retriever.embedding_model = service.embedding_model
    service.generator = FakeGenerator()

    service.ingest_local("user_alice", "data/sample_emails/user_alice")
    service.ingest_local("user_bob", "data/sample_emails/user_bob")

    alice_result = service.query("user_alice", "What is launch date?", top_k=3)
    bob_result = service.query("user_bob", "What is launch date?", top_k=3)

    alice_sources = {c.source_link for c in alice_result.citations}
    bob_sources = {c.source_link for c in bob_result.citations}

    assert all("user_alice" in src for src in alice_sources)
    assert all("user_bob" in src for src in bob_sources)
