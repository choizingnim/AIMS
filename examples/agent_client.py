"""Retrieve candidates and load one exact revision; never execute downloaded code."""

import json

from sbms.client import client as make_client

with make_client() as client:
    response = client.post(
        "/api/v1/search",
        json={
            "query": "从 PDF 报告中提取表格",
            "mode": "hybrid",
            "namespace": "demo",
            "limit": 3,
        },
    )
    response.raise_for_status()
    candidates = response.json()["results"]
    if not candidates:
        raise SystemExit("No matching skills. Import examples into the demo namespace first.")
    # A real agent can inspect candidate descriptions before selecting a skill.
    chosen = candidates[0]
    response = client.get(chosen["load_url"])
    response.raise_for_status()
    skill = response.json()
    print(
        json.dumps(
            {
                "name": skill["name"],
                "revision": skill["revision"],
                "instructions": skill["instructions"],
                "files": skill["files"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    # Additional resources are fetched only if the agent actually needs them:
    # GET /api/v1/skills/{id}/revisions/{revision}/files?path=references/guide.md
