# v0.2 verification

Verified on 2026-11-25 using Python 3.12 on macOS ARM64 and Docker Linux ARM64.

## Automated checks

The regression suite covers package round trips, resources, duplicate imports, immutable history, version switching, revision numbering after rollback, lifecycle filtering, deletion/restoration, all retrieval modes, namespace/tag filtering, validation, pagination, reindexing, bearer authentication, keyword-only operation, embedding failures, unsafe paths, symlinks, size limits, canonical hashes, bundled examples and HTTP client authentication headers.

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest -q
uv build
```

For PostgreSQL, start a **dedicated test database** and run:

```bash
docker run --rm -d --name sbms-test-db \
  -e POSTGRES_PASSWORD=sbms-test-only -e POSTGRES_DB=sbms_test \
  -p 127.0.0.1:55432:5432 pgvector/pgvector:pg17
SBMS_TEST_DATABASE_URL=postgresql+psycopg://postgres:sbms-test-only@127.0.0.1:55432/sbms_test \
  uv run pytest -q
docker stop sbms-test-db
```

The PostgreSQL fixture resets SBMS tables between tests and refuses a database not named `sbms_test`. Never point it at a live library. CI runs both database configurations with network-free fixture embeddings.

## Real model retrieval

Actual FastEmbed model: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, 384 dimensions. The sample corpus contains eight bundled skills and eight labeled Chinese/English queries. Downloads and model cold-start are excluded from timing. One pass, local loopback HTTP; these are smoke measurements, not a latency SLA or a general retrieval-quality claim.

| Backend | Mode | Recall@5 | NDCG@5 | Median ms |
|---|---|---:|---:|---:|
| SQLite / macOS | Keyword | 1.000 | 1.000 | 1.6 |
| SQLite / macOS | Semantic | 1.000 | 1.000 | 4.9 |
| SQLite / macOS | Hybrid | 1.000 | 1.000 | 4.6 |
| PostgreSQL / Docker | Keyword | 1.000 | 0.954 | 2.8 |
| PostgreSQL / Docker | Semantic | 1.000 | 1.000 | 8.1 |
| PostgreSQL / Docker | Hybrid | 1.000 | 1.000 | 8.5 |

Reproduce with `uv run python benchmarks/evaluate.py --seed`. Select another server with `SBMS_URL`. The benchmark namespace should contain only the bundled examples; `--seed` skips existing identities rather than resetting user data. PostgreSQL full-text ranking and SQLite BM25 differ by design.

## Deployment and interface

Docker image built successfully, and Compose's API and PostgreSQL health checks passed. The real-model benchmark also ran through the Compose API against pgvector. Browser checks exercise search, skill selection, package upload, revision upload and version controls. Built wheel/source distributions were inspected for exclusion of local databases, model caches and credentials.

## Not established by these checks

Large-scale retrieval quality, 10k/100k skill latency, sustained concurrent workloads, per-tenant authorization, external provider availability and agent task-completion improvements. Remote embedding API code is included, but no paid external embedding service was required for validation.
