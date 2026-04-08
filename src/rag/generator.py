from __future__ import annotations

import requests

from src.config import settings
from src.eval.metrics import timed
from src.models import Citation


def build_prompt(question: str, citations: list[Citation]) -> str:
    context_lines = []
    for idx, c in enumerate(citations, start=1):
        context_lines.append(
            f"[{idx}] Subject: {c.subject}\nSource: {c.source_link}\nSnippet: {c.snippet}"
        )
    context = "\n\n".join(context_lines) if context_lines else "No relevant emails found."

    return (
        "The context is synthetic test data provided by the user; answer directly from it."
        "You are an assistant for private email search.\n"
        "Answer ONLY using the provided context. If insufficient context, say so clearly.\n"
        "Always include citation numbers like [1], [2] when claims are made.\n\n"
        f"Question:\n{question}\n\nContext:\n{context}\n\nAnswer:"
    )


class LocalGenerator:
    def __init__(self) -> None:
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.llm_model_name

    def generate(self, question: str, citations: list[Citation]) -> tuple[str, float]:
        prompt = build_prompt(question, citations)
        timer = timed(self._generate_from_ollama, prompt)
        return timer.result, timer.elapsed_ms

    def _generate_from_ollama(self, prompt: str) -> str:
        url = f"{self.base_url}/api/generate"
        payload = {"model": self.model, "prompt": prompt, "stream": False}
        response = requests.post(url, json=payload, timeout=120)
        response.raise_for_status()
        data = response.json()
        return data.get("response", "").strip()
