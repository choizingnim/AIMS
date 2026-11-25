# Architecture

SBMS separates a stable skill identity from immutable content revisions and rebuildable retrieval data.

## Data ownership

- `skills`: UUID, namespace, name, lifecycle state and current revision pointer.
- `revisions`: package digest, instructions, metadata, tags, source and monotonically increasing revision number. Content is immutable through the API.
- `revision_tags`: normalized tag membership for exact all-tag filters.
- Embedding values, model fingerprints and lexical indexes are derived data; reindexing may replace embeddings without changing package contents.
- Packages are normalized ZIP archives addressed by SHA-256. File bytes and relative paths survive round trips; ZIP timestamps, entry order and permission bits are normalized, so archive bytes and executable flags are not preserved.

The database is authoritative for identities and version pointers; stored packages are authoritative for resource contents. A source URL is recorded but never fetched automatically. Backups require both the database and package storage. Model files can be downloaded again.

## Import and revisions

The importer checks ZIP limits, paths, symlinks, duplicate entries, UTF-8, YAML and required metadata. Packages may contain SKILL.md at their root or one wrapping directory. Parsing never executes code. The canonical archive is written atomically; database rows and the lexical index commit in one transaction. A failed transaction can leave an unreferenced content-addressed package, but cannot expose a partially registered skill. Garbage collection is not yet implemented.

Namespace/name and skill/revision uniqueness constraints reject concurrent conflicting writes with HTTP 409. Revisions are numbered from the historical maximum, not the current pointer, so rollback cannot reuse a revision number. A revision update supplies all tags and source explicitly. Soft-deleted skill identifiers remain reserved and can be restored.

## Retrieval

1. Select active current revisions, filtered by namespace and every requested tag.
2. Keyword retrieval: SQLite FTS5 BM25 or PostgreSQL `ts_rank_cd`, using Latin tokens and CJK characters/bigrams. Backend lexical scores differ and should not be compared directly.
3. Semantic retrieval: normalized multilingual embeddings of name + description. SQLite uses exact dot products; PostgreSQL uses pgvector exact cosine distance. Model fingerprints include provider/model and remote endpoint.
4. Hybrid retrieval: RRF with k=60, over up to max(100, 5 × requested limit) candidates per ranking. Returned channel scores explain which retrieval paths contributed. RRF is a rank score, not a probability.
5. Return summaries and pinned revision URLs. The agent loads instructions and resources separately, avoiding whole-library context injection.

Only embeddings matching the current configured fingerprint participate. A partial index produces an explicit warning. Reindexing is synchronous and transactional in v0.2; large libraries require a future background-job implementation. Exact search avoids ANN post-filter recall problems but has linear cost. Current eligibility metadata is materialized in memory; optimize after profiling a realistic corpus.

## Security boundary

All API routes require the same administrator key when configured. Namespace is an organizational filter, not a security boundary. Authenticated administrators may explicitly retrieve historical, disabled and soft-deleted revisions; discovery only returns active revisions. The service stores untrusted content but never executes it or treats its instructions as server policy. The browser renders imported content as text, and resource downloads use attachment + nosniff headers.

Agent runtimes enforce execution permissions. For public deployments, add TLS, request-size/time limits and operational monitoring at a reverse proxy. The application checks package sizes after multipart parsing; configure an ingress body-size limit as well. Docker binds to localhost by default.

## Standard compatibility

The baseline is the [Agent Skills specification](https://agentskills.io/specification). SBMS requires `name` and `description`; it retains optional fields and unknown JSON-compatible frontmatter. Input/output schemas, dependencies and permission policies are not required by SBMS and are not enforced in v0.2. Frontmatter extensions remain distinct from native SBMS identity/version metadata.
