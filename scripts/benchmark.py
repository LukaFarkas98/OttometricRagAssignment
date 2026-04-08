import csv
from pathlib import Path

from src.rag.service import EmailRAGService

QUERIES = [
    "What did Sarah say about the Q4 budget?",
    "Show me emails discussing the API integration project",
    "When did I last hear from the marketing team?",
    "Summarize all conversations about the product launch",
]


def run(user_id: str = "user_alice") -> Path:
    service = EmailRAGService()
    service.ingest_local(user_id=user_id)
    output = Path("data/metrics/benchmark_results.csv")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["question", "retrieval_ms", "generation_ms", "total_ms", "citations_count"],
        )
        writer.writeheader()
        for question in QUERIES:
            res = service.query(user_id=user_id, question=question, top_k=5)
            writer.writerow(
                {
                    "question": question,
                    "retrieval_ms": res.timing["retrieval_ms"],
                    "generation_ms": res.timing["generation_ms"],
                    "total_ms": res.timing["total_ms"],
                    "citations_count": len(res.citations),
                }
            )
    return output


if __name__ == "__main__":
    out = run()
    print(f"Wrote benchmark results to: {out}")
