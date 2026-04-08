from fastapi import FastAPI, HTTPException

from src.models import (
    IngestDriveRequest,
    IngestGmailRequest,
    IngestLocalRequest,
    QueryRequest,
    QueryResponse,
    IngestResponse,
)
from src.rag.service import EmailRAGService

app = FastAPI(title="Local Email RAG API", version="1.0.0")
service = EmailRAGService()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ingest/local", response_model=IngestResponse)
def ingest_local(request: IngestLocalRequest) -> IngestResponse:
    try:
        return service.ingest_local(user_id=request.user_id, folder_path=request.folder_path)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/ingest/gmail", response_model=IngestResponse)
def ingest_gmail(request: IngestGmailRequest) -> IngestResponse:
    try:
        return service.ingest_gmail(user_id=request.user_id, max_results=request.max_results)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=f"Missing Gmail auth file: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/ingest/drive", response_model=IngestResponse)
def ingest_drive(request: IngestDriveRequest) -> IngestResponse:
    try:
        return service.ingest_drive(
            user_id=request.user_id,
            folder_id_or_url=request.folder_id_or_url,
            max_results=request.max_results,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=f"Missing Drive auth file: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
    try:
        return service.query(
            user_id=request.user_id, question=request.question, top_k=request.top_k
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
