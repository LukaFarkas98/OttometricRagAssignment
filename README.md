# Local Email RAG (Fully Local, Open Source)

This project implements an end-to-end local Retrieval-Augmented Generation (RAG) system for email search and question answering.

## Features
- Fully local stack (no OpenAI/Claude API calls).
- Email ingestion from:
  - local `.eml` files (reproducible demo)
  - Gmail API (OAuth desktop flow)
  - Google Drive files (folder ID or folder URL)
- Local embeddings with `sentence-transformers`.
- Local vector storage with `ChromaDB`.
- Local answer generation via `Ollama`.
- Citation-aware responses with source references.
- Per-user data isolation via metadata filtering (`user_id`).
- Metrics for embedding, retrieval, and generation latency.

## Quick Start
1. Create virtual env and install dependencies:
   - `python -m venv .venv`
   - `.venv\\Scripts\\activate`
   - `pip install -r requirements.txt`
2. Run local LLM runtime:
   - Install [Ollama](https://ollama.com/)
   - `ollama pull phi3:mini`
   - `ollama serve`
3. Start API:
   - `uvicorn src.api.main:app --reload --port 8000`
4. Ingest local sample data:
   - `curl -X POST http://localhost:8000/ingest/local -H "Content-Type: application/json" -d "{\"user_id\":\"user_alice\"}"`
5. Query:
   - `curl -X POST http://localhost:8000/query -H "Content-Type: application/json" -d "{\"user_id\":\"user_alice\",\"question\":\"What did Sarah say about the Q4 budget?\",\"top_k\":5}"`

## Gmail Ingestion Setup
1. Create a Google Cloud project and enable Gmail API.
2. Download OAuth Desktop credentials JSON as `credentials.json` in repo root.
3. Call `/ingest/gmail`; first run opens browser for auth and stores `token.json`.

## Google Drive Ingestion Setup
1. In the same Google Cloud project, enable Google Drive API.
2. Reuse the same OAuth Desktop credentials file as `credentials.json`.
3. Call `/ingest/drive`; first run opens browser for auth and stores `token_drive.json`.
4. Provide either:
   - `folder_id_or_url` as a folder URL like `https://drive.google.com/drive/folders/<folder_id>`
   - `folder_id_or_url` as a raw folder ID
   - or omit it to ingest from Drive files visible to the account (up to `max_results`)

Example:
- `curl -X POST http://localhost:8000/ingest/drive -H "Content-Type: application/json" -d "{\"user_id\":\"user_alice\",\"folder_id_or_url\":\"https://drive.google.com/drive/folders/<folder_id>\",\"max_results\":100}"`

Supported conversion types:
- Google Docs -> exported as plain text
- Google Sheets -> exported as CSV text
- Google Slides -> exported as PDF, then text extraction
- PDF / text / csv / markdown / json / xml -> parsed directly

## CLI Demo
- End-to-end demo:
  - `python scripts/demo.py --user-id user_alice`
- Multi-user isolation demo:
  - `python scripts/demo.py --isolation-demo`

## Benchmark Script
- Run required sample queries with timing:
  - `python scripts/benchmark.py`
- Output file:
  - `data/metrics/benchmark_results.csv`

## Project Layout
- `src/ingestion/` - Gmail, Google Drive, and `.eml` ingestion/parsing
- `src/vector/` - embeddings and vector store wrappers
- `src/rag/` - chunking, retrieval, prompt generation, service orchestration
- `src/api/` - FastAPI endpoints
- `src/eval/` - metrics utilities
- `data/sample_emails/` - synthetic user datasets

## Example Queries
- What did Sarah say about the Q4 budget?
- Show me emails discussing the API integration project.
- When did I last hear from the marketing team?
- Summarize all conversations about the product launch.
