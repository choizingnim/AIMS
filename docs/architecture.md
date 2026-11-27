# Architecture

AIMS separates a stable skill identity from immutable content revisions and rebuildable retrieval data.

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

1. Select active current revisions, filtered by namespace, department and every requested tag.
2. Keyword retrieval: SQLite FTS5 BM25 or PostgreSQL `ts_rank_cd`, using Latin tokens and CJK characters/bigrams. Backend lexical scores differ and should not be compared directly.
3. Semantic retrieval: normalized multilingual embeddings of name + description. SQLite uses exact dot products; PostgreSQL uses pgvector exact cosine distance. Model fingerprints include provider/model and remote endpoint.
4. Hybrid retrieval: RRF with k=60, over up to max(100, 5 × requested limit) candidates per ranking. Returned channel scores explain which retrieval paths contributed. RRF is a rank score, not a probability.
5. Return summaries and pinned revision URLs. The agent loads instructions and resources separately, avoiding whole-library context injection.

Only embeddings matching the current configured fingerprint participate. A partial index produces an explicit warning. Reindexing is synchronous and transactional in v0.3; large libraries require a future background-job implementation. Exact search avoids ANN post-filter recall problems but has linear cost. Current eligibility metadata is materialized in memory; optimize after profiling a realistic corpus.

## Department workspace

The frontend is a static HTML/CSS/JavaScript application served by FastAPI. `/` introduces AIMS, `/skills` lists the seven departments, `/skills/{department}` opens a catalog, and `/skills/{department}/{skill_id}` supports direct links to details. `/mcp`, `/agents` and `/assets` serve placeholder views; `/mcp` is not an MCP protocol endpoint.

Department grouping is derived at read time, without adding tables or rewriting packages. A recognized department namespace wins. The eight bundled `demo` skills have an explicit grouping; all other namespaces fall back to Development. List and search filters use the same SQL expression, and summaries expose a `department` field. Department and namespace are independent request filters and both apply when supplied.

New browser imports use the selected department namespace. Browser search stays within that department, while REST and CLI callers can search globally. Department views are organization aids, not access controls.

The catalog and skill details use the real API. Overview totals, the growth percentage and per-skill usage curves come from deterministic demonstration data in `static/app.js`. They are not computed from the skill database or execution events. The optional `scripts/seed_development_skills.py` imports 50 labeled sample packages; it does not synthesize execution telemetry.

## Security boundary

All API routes require the same administrator key when configured. Namespace is an organizational filter, not a security boundary. Authenticated administrators may explicitly retrieve historical, disabled and soft-deleted revisions; discovery only returns active revisions. The service stores untrusted content but never executes it or treats its instructions as server policy. The browser renders imported content as text, and resource downloads use attachment + nosniff headers.

Agent runtimes enforce execution permissions. For public deployments, add TLS, request-size/time limits and operational monitoring at a reverse proxy. The application checks package sizes after multipart parsing; configure an ingress body-size limit as well. Docker binds to localhost by default.

## Standard compatibility

The baseline is the [Agent Skills specification](https://agentskills.io/specification). AIMS requires `name` and `description`; it retains optional fields and unknown JSON-compatible frontmatter. Input/output schemas, dependencies and permission policies are not required by AIMS and are not enforced in v0.3. Frontmatter extensions remain distinct from native identity/version metadata.

## Evolution beyond Skills

v0.3 keeps the modular monolith and the v0.2 persisted schema. MCP service registrations, Agent records, dependency edges, run events and evaluations are proposed extensions, not existing models. Introduce their contracts and migrations incrementally; the [roadmap](roadmap.md) prioritizes a working skill-to-tool integration before a generalized asset governance layer.
