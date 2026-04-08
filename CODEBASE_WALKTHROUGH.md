# Codebase Walkthrough

This document explains what each file and function does in the `src` folder.

## High-level flow

- API receives ingest/query requests in `src/api/main.py`
- `EmailRAGService` orchestrates ingestion and query in `src/rag/service.py`
- Ingestion sources (`local`, `gmail`, `drive`) produce `EmailRecord` objects
- Chunking turns each record into `ChunkRecord` pieces
- Embeddings are generated and stored in Chroma (`VectorStore`)
- Query flow: embed question -> filtered vector search by `user_id` -> generate final answer with citations

## `src/config.py`

- **`Settings` class**: central runtime configuration via environment + defaults.
  - Paths: `data_dir`, `vector_dir`, `sample_email_dir`, `metrics_dir`
  - Models: `embedding_model_name`, `llm_provider`, `llm_model_name`, `ollama_base_url`
  - Retrieval/chunking: `chroma_collection_name`, `default_top_k`, `chunk_size`, `chunk_overlap`
  - Auth/query config: Gmail/Drive credential and token paths, default Gmail/Drive query
- **`settings`**: singleton instance used across project.

## `src/models.py` (data contracts)

- **`EmailRecord`**: normalized ingested document (email or Drive file represented as an email-like record).
- **`ChunkRecord`**: chunk unit stored in vector DB.
- **`Citation`**: response citation entry.
- **`QueryRequest`**: API request schema for query (`top_k` bounded 1..20).
- **`QueryResponse`**: API response schema with `answer`, `citations`, `timing`.
- **`IngestLocalRequest`**, **`IngestGmailRequest`**, **`IngestDriveRequest`**: ingest endpoint payload schemas.

## `src/api/main.py` (FastAPI entrypoints)

- **`app`**: FastAPI app metadata/title/version.
- **`service`**: single `EmailRAGService` instance.
- **`health()`** (`GET /health`): returns `{"status":"ok"}`.
- **`ingest_local()`** (`POST /ingest/local`): loads local emails for a user, indexes them.
- **`ingest_gmail()`** (`POST /ingest/gmail`): pulls Gmail messages and indexes.
- **`ingest_drive()`** (`POST /ingest/drive`): pulls Google Drive files and indexes.
- **`query()`** (`POST /query`): retrieves user-filtered relevant chunks and generates answer.
- All endpoints wrap exceptions and map to HTTP errors.

## `src/rag/service.py` (orchestration layer)

Class: **`EmailRAGService`**

- **`__init__`**: creates data dir; initializes embedding model, vector store, retriever, generator.
- **`ingest_local(user_id, folder_path)`**:
  - calls `load_local_emails`
  - indexes via `_index_emails(..., count_key="emails_ingested")`
- **`ingest_gmail(user_id, max_results)`**:
  - uses `GmailClient.fetch_messages`
  - indexes with email count key
- **`ingest_drive(user_id, folder_id_or_url, max_results)`**:
  - uses `DriveClient.fetch_files`
  - indexes with file count key (`files_ingested`)
- **`_index_emails(emails, count_key)`**:
  - converts records to chunks (`email_to_chunks`)
  - embeds chunk text (`EmbeddingModel.encode`) with timing
  - writes to vector DB (`VectorStore.upsert_chunks`)
  - appends ingestion metrics CSV row
  - returns count/chunks/timing dict
- **`query(user_id, question, top_k)`**:
  - runs retrieval (`Retriever.retrieve`) with user filter
  - runs generation (`LocalGenerator.generate`)
  - logs query metrics CSV
  - returns `QueryResponse`

## `src/rag/chunking.py`

- **`chunk_text(text, chunk_size, chunk_overlap)`**:
  - sliding-window chunking with overlap
  - trims chunk text and skips empty results
- **`email_to_chunks(email)`**:
  - combines email body + attachment text
  - chunks combined text with configured chunk size/overlap
  - builds `ChunkRecord` list with metadata (`user_id`, `email_id`, subject, source, timestamp)

## `src/rag/retriever.py`

Class: **`Retriever`**

- **`__init__(embedding_model, vector_store)`**: dependency injection.
- **`retrieve(question, user_id, top_k)`**:
  - embeds question
  - queries vector DB with `user_id` filter
  - maps raw docs+metadata into `Citation` objects
  - returns `(citations, retrieval_ms)`

## `src/rag/generator.py`

- **`build_prompt(question, citations)`**:
  - creates instruction + context prompt
  - formats each citation as `[n] Subject / Source / Snippet`
Class: **`LocalGenerator`**
- **`__init__`**: stores Ollama base URL and model name from settings
- **`generate(question, citations)`**:
  - builds prompt
  - times `_generate_from_ollama`
- **`_generate_from_ollama(prompt)`**:
  - POST to Ollama `/api/generate` (non-streaming)
  - returns trimmed response text

## `src/vector/embeddings.py`

Class: **`EmbeddingModel`**

- **`__init__(model_name=None)`**:
  - loads SentenceTransformer model
- **`encode(texts)`**:
  - computes normalized embeddings
  - returns Python list-of-lists (for DB storage/query)

## `src/vector/store.py`

Class: **`VectorStore`**

- **`__init__(collection_name=None)`**:
  - initializes persistent Chroma client at configured path
  - opens/creates collection
- **`upsert_chunks(chunks, embeddings)`**:
  - upserts ids, vectors, original chunk text, and metadata
  - returns number of chunks processed
- **`query(query_embedding, user_id, top_k=5)`**:
  - vector similarity search
  - enforces user isolation via `where={"user_id": user_id}`
  - returns metadatas/documents/distances

## `src/eval/metrics.py`

- **`TimerResult` dataclass**: wraps function result + elapsed ms.
- **`timed(callable_obj, *args, **kwargs)`**:
  - measures execution duration and returns `TimerResult`
- **`append_metric_row(file_name, row)`**:
  - ensures metrics dir exists
  - appends CSV row, writing header once when file is new
  - returns target path

## `src/ingestion/local_loader.py`

- **`load_local_emails(user_id, folder_path=None)`**:
  - resolves root folder (`folder_path` or `sample_email_dir/user_id`)
  - recursively reads `.eml` files
  - parses each using `parse_eml`
  - if sibling attachment directory exists (same name as eml without suffix), extracts text from files via `extract_attachment_text`
  - appends attachment text to `EmailRecord.attachments_text`
  - returns list of records

## `src/ingestion/email_parser.py`

- **`_payload_to_text(msg)`**:
  - extracts text from email payload
  - handles multipart/plain/html
  - skips attachment parts
  - strips HTML via BeautifulSoup when needed
- **`parse_eml(path, user_id)`**:
  - parses `.eml` with stdlib email parser
  - extracts From/To/Subject/Date/body
  - generates stable short `email_id` from message-id fallback
  - returns `EmailRecord` with `local://` source link

## `src/ingestion/attachments.py`

- **`extract_attachment_text(path)`**:
  - supports `.txt`, `.md`, `.csv` via text read
  - supports `.pdf` via `pypdf`
  - unsupported types return empty string
  - errors are swallowed for resilience

## `src/ingestion/gmail_client.py`

- **`_decode_body(data)`**:
  - base64url-decodes Gmail payload data
  - HTML stripped to plain text if HTML detected
Class: **`GmailClient`**
- **`__init__`**: builds Gmail service client
- **`_build_service()`**:
  - loads token if exists
  - refreshes expired creds or runs OAuth flow
  - writes token file
  - returns Gmail API client
- **`fetch_messages(user_id, max_results=25, query="")`**:
  - lists message IDs
  - fetches each full message
  - converts each via `_to_record`
- **`_to_record(raw_msg, user_id)`**:
  - extracts headers/body/date
  - creates stable hash id
  - returns `EmailRecord` with Gmail web link

## `src/ingestion/drive_client.py`

- **`resolve_folder_id(folder_id_or_url)`**:
  - accepts raw folder id or parses folder id from Drive URL
- **`_decode_google_doc_bytes(raw)`**: utf-8 decode helper
- **`_decode_pdf_bytes(raw)`**: PDF-to-text helper
- **`_decode_csv_bytes(raw)`**: CSV rows to pipe-separated text
Class: **`DriveClient`**
- **`__init__`**: builds Drive service client
- **`_build_service()`**:
  - token load/refresh/OAuth
  - writes Drive token
  - returns Drive API client
- **`_download_file(file_id)`**: downloads binary file bytes
- **`_export_google_file(file_id, mime_type)`**:
  - exports Google-native docs (Docs/Sheets/Slides) to requested format
- **`_file_to_text(file_meta)`**:
  - converts various file MIME types to text
  - skips folders and unsupported Google app types
- **`fetch_files(user_id, folder_id_or_url=None, max_results=100)`**:
  - builds Drive query (global + optional folder restriction)
  - paginates file listing
  - converts each file to text safely
  - skips empty/failed files
  - maps each file into `EmailRecord` (Drive represented as email-like doc)

## Package `__init__.py` files

- `src/__init__.py`
- `src/api/__init__.py`
- `src/ingestion/__init__.py`
- `src/rag/__init__.py`
- `src/vector/__init__.py`
- `src/eval/__init__.py`

All are docstring-only package markers; no logic/functions.
