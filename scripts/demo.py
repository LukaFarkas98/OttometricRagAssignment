import argparse
import json
from pathlib import Path

from src.rag.service import EmailRAGService


DEFAULT_QUERIES = [
    "What did Sarah say about the Q4 budget?",
    "Show me emails discussing the API integration project",
    "When did I last hear from the marketing team?",
    "Summarize all conversations about the product launch",
]


def run_demo(user_id: str, folder: str | None) -> None:
    service = EmailRAGService()
    ingest_result = service.ingest_local(user_id=user_id, folder_path=folder)
    print("Ingest result:")
    print(json.dumps(ingest_result, indent=2))

    for question in DEFAULT_QUERIES:
        result = service.query(user_id=user_id, question=question, top_k=5)
        print("\nQuestion:", question)
        print("Answer:", result.answer)
        print("Timing:", result.timing)
        print("Citations:")
        for citation in result.citations:
            print(f"- {citation.subject} ({citation.source_link})")


def run_isolation_demo() -> None:
    service = EmailRAGService()
    base = Path("data/sample_emails")
    service.ingest_local("user_alice", str(base / "user_alice"))
    service.ingest_local("user_bob", str(base / "user_bob"))

    q = "What is the launch date?"
    alice = service.query("user_alice", q, top_k=3)
    bob = service.query("user_bob", q, top_k=3)
    print("Alice answer:", alice.answer)
    print("Bob answer:", bob.answer)
    print("Alice citations:", [c.email_id for c in alice.citations])
    print("Bob citations:", [c.email_id for c in bob.citations])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Local Email RAG demo")
    parser.add_argument("--user-id", default="user_alice")
    parser.add_argument("--folder", default=None)
    parser.add_argument("--isolation-demo", action="store_true")
    args = parser.parse_args()

    if args.isolation_demo:
        run_isolation_demo()
    else:
        run_demo(user_id=args.user_id, folder=args.folder)
