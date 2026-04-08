from datetime import datetime
from typing import List

from pydantic import BaseModel, Field


class EmailRecord(BaseModel):
    email_id: str
    user_id: str
    sender: str
    recipient: str
    subject: str
    body: str
    timestamp: datetime
    source_link: str
    attachments_text: str = ""


class ChunkRecord(BaseModel):
    chunk_id: str
    email_id: str
    user_id: str
    section: str
    text: str
    source_link: str
    subject: str
    timestamp: str


class Citation(BaseModel):
    email_id: str
    subject: str
    source_link: str
    snippet: str


class QueryRequest(BaseModel):
    user_id: str
    question: str
    top_k: int = Field(default=5, ge=1, le=20)


class QueryResponse(BaseModel):
    answer: str
    citations: List[Citation]
    timing: dict


class IngestLocalRequest(BaseModel):
    user_id: str
    folder_path: str | None = None


class IngestGmailRequest(BaseModel):
    user_id: str
    max_results: int = Field(default=25, ge=1, le=500)


class IngestDriveRequest(BaseModel):
    user_id: str
    folder_id_or_url: str | None = None
    max_results: int = Field(default=100, ge=1, le=1000)

class IngestResponse(BaseModel):
    items_ingested: int = Field(ge=0)
    chunks_indexed: int = Field(ge=0)
    embedding_ms: float = Field(ge=0)
    source: str = Field(min_length=1, max_length=20)