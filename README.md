# SBMS

**Manage Skills Like Databases.**

[中文说明](README.zh-CN.md) · [Architecture](docs/architecture.md) · [API guide](docs/api.md) · [Roadmap](docs/roadmap.md)

SBMS (SkillBase Management System) is a self-hosted catalog for agent skills. Import standard skill directories, retain immutable revisions, retrieve capabilities with keyword or multilingual semantic search, and load the exact version an agent needs.

**v0.2.0** includes a browser interface, REST API, CLI, local multilingual embeddings, hybrid retrieval, SQLite for local use, and PostgreSQL + pgvector deployment. It manages and distributes skill packages; execution stays with your agent runtime.

## Quick start

Requirements: Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/choizingnim/SBMS.git
cd SBMS
uv sync --frozen
uv run sbms serve
```

Open **http://127.0.0.1:8000** for the management interface or **http://127.0.0.1:8000/docs** for interactive API documentation. SQLite and packages are created under `.sbms/`.

In another terminal:

```bash
# Import eight examples and evaluate keyword / semantic / hybrid retrieval.
uv run python benchmarks/evaluate.py --seed
# Ask for a capability in either language.
uv run sbms search '从 PDF 中提取表格' --namespace demo
# Demonstrate agent discovery and loading an exact revision.
uv run python examples/agent_client.py
```

The first import or semantic query downloads the local multilingual model (about 220 MB; internet access required). Subsequent inference runs locally. The model and package cache are excluded from Git. For immediate keyword-only use:

```bash
SBMS_EMBEDDING_PROVIDER=none uv run sbms serve
uv run sbms import examples/skills/pdf-tables --namespace demo
uv run sbms search 'PDF 表格' --mode keyword
```

After enabling a model, run `uv run sbms reindex` to index previously imported revisions. Hybrid/semantic requests return an explicit error when embeddings are disabled; they never silently pretend to use semantic search.

## Docker: PostgreSQL + pgvector

```bash
cp .env.example .env
docker compose up --build -d
```

The interface is available at http://127.0.0.1:8000. PostgreSQL data, skill packages and the model cache use named volumes. `docker compose down` preserves them; `docker compose down -v` deletes them. The database is not published to the host. The API port binds to localhost by default.

Set `SBMS_API_KEY` before sharing the service beyond your machine. All `/api/v1/*` routes then require `Authorization: Bearer <key>`; the browser interface has a key input. This release has one administrator key, **not** per-user or per-namespace authorization. Health and API schema pages remain public. Use a TLS reverse proxy for a remote deployment.

## What you can do

| Capability | v0.2 behavior |
|---|---|
| Import / export | ZIP packages with `SKILL.md`, scripts, references and assets; file bytes retained |
| CRUD | Create, read, revise, soft-delete and restore skills |
| Versions | Immutable content snapshots; activate any existing revision without overwriting history |
| Organization | Namespace + name uniqueness, revision tags, source and content SHA-256 |
| Keyword search | SQLite FTS5 or PostgreSQL full-text search; Latin tokens and CJK character/bigram tokens |
| Semantic search | Local multilingual FastEmbed model, or a configurable OpenAI-compatible embeddings API |
| Hybrid search | Reciprocal rank fusion (RRF) of keyword and vector rankings |
| Filters | Active current versions only; namespace and all requested tags applied before final top-k |
| Agent access | Search summaries, load pinned instructions, fetch individual resources or the whole package |
| Management | Browser interface, CLI, OpenAPI documentation and bearer authentication |

## CLI examples

```bash
uv run sbms import ./my-skill --namespace team --tags research,pdf --source https://example.org/source
uv run sbms list --namespace team
uv run sbms search 'summarize an academic paper' --mode hybrid --limit 5
# Replace SKILL_ID with the id returned by import/list.
uv run sbms import ./my-skill --skill-id SKILL_ID --tags research,pdf
uv run sbms export SKILL_ID 1 ./skill-r1.zip
uv run sbms reindex
```

Revision uploads supply the complete new package, tags and source; omitted tags/source become empty rather than inheriting old values. `SBMS_URL` selects a different server; export `SBMS_API_KEY` for authenticated CLI calls. Use `/docs` or the interface to change status, switch the active revision or soft-delete.

## Configuration

Copy `.env.example` to `.env` for server settings. CLI connection settings are shell environment variables.

| Variable | Default / purpose |
|---|---|
| `SBMS_DATABASE_URL` | `sqlite:///.sbms/sbms.db`; Compose supplies a PostgreSQL connection |
| `SBMS_DATA_DIR` | `.sbms`; packages and downloaded models |
| `SBMS_EMBEDDING_PROVIDER` | `fastembed`, `openai`, or `none` |
| `SBMS_EMBEDDING_MODEL` | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` |
| `SBMS_EMBEDDING_BASE_URL` | `https://api.openai.com/v1`; only used by `openai` provider |
| `SBMS_EMBEDDING_API_KEY` | Credentials for the configured embedding endpoint |
| `SBMS_API_KEY` | Optional shared administrator bearer key |
| `SBMS_MAX_UPLOAD_BYTES` | 20 MiB compressed ZIP limit |
| `SBMS_MAX_PACKAGE_BYTES` | 50 MiB uncompressed package limit |
| `SBMS_MAX_PACKAGE_FILES` | 2,000 archive entries |

For a remote embedding API set the provider, model, base URL and credentials together. Skill names/descriptions and search queries are sent to that provider. Local FastEmbed keeps inference on your machine. Changing the provider/model/endpoint requires reindexing. A model's vectors are never mixed with a different configured model.

## Development and verification

```bash
uv sync --frozen
uv run ruff check .
uv run ruff format --check .
uv run pytest -q
uv build
```

Tests use an explicitly labeled deterministic embedding fixture to exercise ranking and filtering without network access. `benchmarks/evaluate.py` uses the **real configured model**. The eight bundled examples are a smoke evaluation, not evidence of production-scale retrieval quality. PostgreSQL tests require a dedicated database named `sbms_test`; see [verification](docs/verification.md).

## Scope and limitations

v0.2 uses exact vector similarity for predictable filtered results. SQLite evaluates vectors in process; PostgreSQL uses pgvector cosine distance. This release does not claim ANN acceleration or a validated 10,000-skill latency target. The current retrieval path materializes eligible metadata; scale, concurrent indexing and query latency need profiling on your own corpus.

The default semantic model truncates inputs to 128 tokens. Embeddings use skill name + description; keyword search additionally indexes tags and instructions. Short, specific descriptions matter. CJK bigrams provide a basic Chinese keyword baseline rather than linguistic segmentation.

SkillQL, dependency resolution, execution/sandboxing, automatic composition, multi-tenant permissions, Git sync and an MCP adapter are planned, not implemented. Initial schema creation is automatic; this first release has no upgrade migrations from another SBMS schema. Back up both the database and package directory together.

## License

[MIT](LICENSE). Bundled example skills are also MIT. Dependencies and downloaded embedding models retain their own licenses. Imported third-party skills retain their original licensing; importing does not relicense them.
