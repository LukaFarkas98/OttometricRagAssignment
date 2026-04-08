# Evaluation Report

## Performance Benchmarks
The implementation records:
- `embedding_ms` and `embedding_ms_per_doc` during ingestion
- `retrieval_ms`, `generation_ms`, and `total_ms` during query

Metric files:
- `data/metrics/ingestion_metrics.csv`
- `data/metrics/query_metrics.csv`
- `data/metrics/benchmark_results.csv` (from scripted benchmark run)

## Accuracy Observations
- Answers are grounded in retrieved snippets and include references.
- Quality depends on:
  - chunk quality
  - embedding model quality
  - selected local LLM
- Prompting enforces “use provided context only” to reduce unsupported claims.

## Challenges and Solutions
- **Challenge**: local inference performance varies by hardware.
  - **Solution**: default lightweight model with documented upgrade path.
- **Challenge**: preventing cross-user leakage.
  - **Solution**: strict metadata filtering with `user_id` at query time and test coverage.

## Limitations
- No advanced ranking re-ranker in retrieval path.
- API currently uses explicit `user_id` parameter (not full auth-backed identity).

## Potential Improvements
- Add hybrid search (keyword + vector) for better precision.
- Add reranker model for stronger citation relevance.
- Add background ingestion jobs and dedupe cache for large mailboxes.
- Add real auth layer and map auth principal -> `user_id`.
- Expand attachment support (DOCX, PPTX, etc.).
