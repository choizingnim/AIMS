# Configuration

AIMS v0.3 retains the `sbms` Python package, `SBMS_*` variables and `.sbms/` directory for compatibility with SBMS v0.2. Both `aims` and `sbms` launch the same CLI. No database schema migration is needed for this release.

## Server settings

The server reads environment variables and an optional `.env` in its working directory. Environment variables take precedence. Paths below are relative to that working directory.

| Variable | Default | Purpose |
|---|---|---|
| `SBMS_DATABASE_URL` | `sqlite:///.sbms/sbms.db` | SQLite or `postgresql+psycopg://...` database |
| `SBMS_DATA_DIR` | `.sbms` | Canonical packages and local model cache |
| `SBMS_API_KEY` | Empty | Optional shared administrator bearer key |
| `SBMS_EMBEDDING_PROVIDER` | `fastembed` | `fastembed`, `openai` or `none` |
| `SBMS_EMBEDDING_MODEL` | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | Provider model identifier |
| `SBMS_EMBEDDING_BASE_URL` | `https://api.openai.com/v1` | Base URL for an OpenAI-compatible embedding API |
| `SBMS_EMBEDDING_API_KEY` | Empty | Embedding-provider credential, separate from the administrator key |
| `SBMS_MAX_UPLOAD_BYTES` | `20971520` | Maximum uploaded ZIP size: 20 MiB |
| `SBMS_MAX_PACKAGE_BYTES` | `52428800` | Maximum expanded package size: 50 MiB |
| `SBMS_MAX_PACKAGE_FILES` | `2000` | Maximum package file count |

Bind address and port are CLI options: `uv run aims serve --host 127.0.0.1 --port 8000`. The local application is available at `/`; `/docs` provides interactive REST documentation. `/health` is public and reports version, database type, embedding provider and whether authentication is enabled.

## Embedding providers

### Local inference

The default FastEmbed model computes multilingual, 384-dimensional vectors on the host. Its first use downloads approximately 220 MB into the model cache. Imports embed each skill's name and description; semantic queries embed the query. Instructions and tags also contribute to the separate keyword index. The embedding model's token limit means long descriptions can be truncated.

### Keyword-only operation

```bash
SBMS_EMBEDDING_PROVIDER=none uv run aims serve
```

Imports and keyword retrieval remain available. Select Keyword in the browser, use `--mode keyword` in the CLI, or set `"mode":"keyword"` in API search requests. Semantic and hybrid requests require an enabled provider. After enabling one, run `uv run aims reindex` to populate embeddings for existing revisions.

### Remote inference

Configure all relevant values in `.env` or the server environment:

```dotenv
SBMS_EMBEDDING_PROVIDER=openai
SBMS_EMBEDDING_MODEL=text-embedding-3-small
SBMS_EMBEDDING_BASE_URL=https://api.openai.com/v1
SBMS_EMBEDDING_API_KEY=YOUR_PROVIDER_KEY
```

The provider receives skill names, descriptions and search queries. Provider access, pricing and data policies are independent of AIMS. Do not commit real credentials. Changing the provider, model or remote endpoint changes the embedding fingerprint; run `uv run aims reindex` before expecting complete semantic results. Reindexing is synchronous in this release.

## CLI and agent clients

`aims` and `sbms` are interchangeable. Network commands, the benchmark and `examples/agent_client.py` read `SBMS_URL` (default `http://127.0.0.1:8000`) and `SBMS_API_KEY` from the **process environment**, not from `.env`:

```bash
export SBMS_URL=http://127.0.0.1:8000
export SBMS_API_KEY=YOUR_ADMIN_KEY
uv run aims list
uv run aims search 'review an API change' --namespace development
```

Omit the key when the server has authentication disabled. The browser's Connection settings accepts the same key. All protected operations share administrator privileges; departments and namespaces are organizational filters, not authorization scopes.

## Docker Compose

```bash
cp .env.example .env
docker compose up --build -d
docker compose logs -f api
```

Compose selects its PostgreSQL service and `/data` package storage automatically. Its application port binds only to localhost. Change the host port with `SBMS_PORT` and database password with `SBMS_DB_PASSWORD`. Set passwords before initializing a fresh database; changing the variable alone does not change credentials stored in an existing PostgreSQL volume. The supplied Compose file forwards the API key and embedding settings; other server overrides must be added to its `environment` section.

For access beyond localhost, configure an administrator key, TLS and reverse-proxy request-size/time limits. Application package checks occur after multipart parsing, so the proxy should also enforce upload limits. The application does not provide per-user accounts, RBAC or tenant isolation.

## Data and upgrades

Back up the database **and** package storage together. Packages contain the authoritative resource bytes; the database contains identities, revision pointers and metadata. The model cache can be downloaded again.

Local data remains in `.sbms/`; Compose uses `postgres` and `packages` named volumes. `docker compose down` preserves volumes; `docker compose down -v` deletes them. Keep a consistent working directory for local SQLite deployments, and preserve the original `SBMS_DATA_DIR` and database URL when upgrading.

Existing namespaces are not rewritten by v0.3. The new department views derive their grouping from namespaces and a small mapping for bundled demo skills. See [Architecture](architecture.md#department-workspace).
