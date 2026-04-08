from __future__ import annotations

from src.config import settings
from src.models import ChunkRecord, EmailRecord


def chunk_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    if not text.strip():
        return []
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(text):
            break
        start = max(end - chunk_overlap, 0)
    return chunks


def email_to_chunks(email: EmailRecord) -> list[ChunkRecord]:
    combined = email.body
    if email.attachments_text.strip():
        combined += f"\n\nAttachments:\n{email.attachments_text}"
    chunks = chunk_text(
        combined,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )

    out: list[ChunkRecord] = []
    for idx, text in enumerate(chunks):
        out.append(
            ChunkRecord(
                chunk_id=f"{email.email_id}:{idx}",
                email_id=email.email_id,
                user_id=email.user_id,
                section=f"chunk_{idx}",
                text=text,
                source_link=email.source_link,
                subject=email.subject,
                timestamp=email.timestamp.isoformat(),
            )
        )
    return out
