# API guide

Interactive documentation: `GET /docs`. OpenAPI schema: `GET /openapi.json`.

When `SBMS_API_KEY` is set, supply `Authorization: Bearer <key>` on all routes below.

| Method | Path | Behavior |
|---|---|---|
| POST | `/api/v1/skills/import` | Multipart ZIP `file`, `namespace` (default), comma-separated `tags`, optional `source` |
| GET | `/api/v1/skills` | List current versions; namespace/status, limit ≤ 200, offset |
| GET | `/api/v1/skills/{id}` | Current instructions and metadata |
| PATCH | `/api/v1/skills/{id}` | Set status (`active`, `disabled`, `deprecated`) and/or current_revision |
| DELETE | `/api/v1/skills/{id}` | Soft-delete; PATCH status to restore |
| POST | `/api/v1/skills/{id}/revisions` | Multipart full replacement package, tags and source; name must stay the same |
| GET | `/api/v1/skills/{id}/revisions` | Historical revisions |
| GET | `/api/v1/skills/{id}/revisions/{number}` | Pinned instructions, metadata, file list and download URL |
| GET | `/api/v1/skills/{id}/revisions/{number}/package` | Download canonical ZIP |
| GET | `/api/v1/skills/{id}/revisions/{number}/files?path=...` | Download a resource by exact relative path |
| POST | `/api/v1/search` | keyword, semantic or hybrid retrieval |
| POST | `/api/v1/admin/reindex` | Rebuild all revision embeddings with the configured model |

Example search:

```bash
curl http://127.0.0.1:8000/api/v1/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"提取 PDF 表格","mode":"hybrid","namespace":"demo","tags":["demo"],"limit":5}'
```

Responses include ranked candidates with `skill_id`, `revision`, `score`, individual retrieval scores, `load_url` and `download_url`. Only active current revisions appear in search; historical versions remain addressable by administrators.

A typical agent calls search, examines candidate descriptions, chooses a pinned revision, loads its instructions and then fetches only required resources. See `examples/agent_client.py`. SBMS does not choose tools, execute scripts or override the runtime's permissions.

Errors: 401 invalid/missing key; 404 missing skill/revision/resource; 409 duplicate identity or concurrent revision conflict; 422 invalid parameters/package; 503 unavailable embedding/search provider. No partial import is committed on embedding failure.
