# Architecture Document

## System Design
The system is a local-first RAG pipeline for email retrieval and grounded response generation.

Flow:
1. Ingest email data from local synthetic .eml files, google drive files with DriveApi or gmails with Gmail API.
2. Parse metadata (`sender`, `recipient`, `subject`, `timestamp`) and normalized body text.
3. Chunk long email content and attach metadata per chunk, including `user_id`.
4. Generate embeddings locally with `sentence-transformers`.
5. Persist vectors and metadata in local ChromaDB.
6. For each query, retrieve top-k chunks filtered by `user_id`.
7. Build a constrained prompt and generate answer using local LLM in Ollama.
8. Return answer + citations + latency metrics.

## Component Choices
- **FastAPI**: lightweight and clear API surface for ingestion and query.
- **ChromaDB**: simple local persistence and metadata filtering for isolation.
- **SentenceTransformer (BGE-small)**: good quality/speed tradeoff for CPU usage.
- **Ollama + phi3:mini**: fully local inference with low setup complexity.

## Embedding Model Rationale
`BAAI/bge-small-en-v1.5` was selected as a practical default for laptop hardware:
- lower memory footprint than larger embedding models
- good semantic retrieval quality for short business email content
- easy swap path via environment config

## LLM Selection and Quantization Strategy
- Runtime: Ollama with local quantized model packages.
- Default model: `phi3:mini` for speed and broad hardware support.
- Optional upgrade path: `llama3.1:8b-instruct` for quality if resources allow.
- Tradeoff documented: bigger models improve answer quality but increase latency and RAM/VRAM requirements.

## Vector DB Configuration
- Persistent path: `data/vector_store`.
- Default collection: `emails`.
- Chunk metadata includes:
  - `email_id`
  - `user_id`
  - `subject`
  - `source_link`
  - `timestamp`
- Metadata filters enforce tenant boundaries at query time.

## Multi-User Implementation Approach
Current implementation uses metadata-based tenant isolation:
- Every indexed chunk stores a `user_id`.
- Retrieval always applies `where={"user_id": <request_user_id>}`.
- API contracts require `user_id` for ingest/query.
- Isolation is verified with test coverage and demo flow for two users.

Future hardening options:
- per-user collection namespaces in addition to metadata filters
- authenticated identity mapping to user_id
- RBAC and audit logs for production
