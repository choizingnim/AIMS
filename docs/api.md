# AIMS API guide

Interactive documentation: `GET /docs`. OpenAPI schema: `GET /openapi.json`.

When `SBMS_API_KEY` is set, supply `Authorization: Bearer <key>` on all routes below.

| Method | Path | Behavior |
|---|---|---|
| POST | `/api/v1/skills/import` | Multipart ZIP `file`, `namespace` (default), comma-separated `tags`, optional `source` |
| GET | `/api/v1/skills` | List current versions; namespace/department/status, limit ≤ 200, offset |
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

## Search and department filters

`GET /api/v1/skills` accepts `namespace`, `department`, `status`, `limit` (1–200) and `offset`. The default list excludes deleted skills; `status=deleted` lists them explicitly. Search accepts `query`, `mode`, `namespace`, `department`, `tags` and `limit` (1–100). Search always returns only active current revisions, and all requested tags must match.

Department values are `development`, `operations`, `marketing`, `finance`, `human-resources`, `product` and `sales`. An unknown department returns HTTP 422. Omit `department` for a global query; supplying both department and namespace applies both filters. Skill summaries and search hits include the derived department. Grouping does not change package metadata or provide an authorization boundary.

```bash
curl 'http://127.0.0.1:8000/api/v1/skills?department=development&limit=20&offset=0'

curl http://127.0.0.1:8000/api/v1/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"review code","mode":"hybrid","department":"development","limit":5}'
```

Global search within a namespace:

```bash
curl http://127.0.0.1:8000/api/v1/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"提取 PDF 表格","mode":"hybrid","namespace":"demo","tags":["demo"],"limit":5}'
```

Responses include ranked candidates with `skill_id`, `revision`, `score`, individual retrieval scores, `load_url` and `download_url`. Only active current revisions appear in search; historical versions remain addressable by administrators.

A typical agent calls search, examines candidate descriptions, chooses a pinned revision, loads its instructions and then fetches only required resources. See `examples/agent_client.py`. AIMS does not choose tools, execute scripts or override the runtime's permissions.

Errors: 401 invalid/missing key; 404 missing skill/revision/resource; 409 duplicate identity or concurrent revision conflict; 422 invalid parameters/package; 503 unavailable embedding/search provider. No partial import is committed on embedding failure.

## Browser routes and compatibility

`/`, `/skills`, `/skills/{department}` and `/skills/{department}/{skill_id}` serve the browser application. Data still loads through the protected API. `/mcp`, `/agents` and `/assets` are placeholder browser pages, not asset APIs or protocol endpoints. The Skill REST contract stays under `/api/v1`; v0.3 adds optional department filters and response metadata.

`GET /health` remains public. Set the administrator key on the server and supply a bearer header for all `/api/v1` calls when authentication is enabled. The CLI still uses `SBMS_URL` and `SBMS_API_KEY`; see [Configuration](configuration.md).
