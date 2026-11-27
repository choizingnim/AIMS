import json
from pathlib import Path

import typer

from sbms.client import client
from sbms.packages import pack_directory

app = typer.Typer(help="AIMS: Agent Infrastructure Management System.", no_args_is_help=True)


def show(response):
    if response.is_error:
        typer.echo(f"HTTP {response.status_code}: {response.text}", err=True)
        raise typer.Exit(1)
    typer.echo(json.dumps(response.json(), indent=2, ensure_ascii=False))


@app.command()
def serve(host: str = "127.0.0.1", port: int = 8000):
    """Run the API and browser interface."""
    import uvicorn

    uvicorn.run("sbms.main:create_app", factory=True, host=host, port=port)


@app.command("import")
def import_skill(
    directory: Path,
    namespace: str = "default",
    tags: str = "",
    source: str = "",
    skill_id: str | None = None,
):
    """Import a directory; use --skill-id to publish a new revision."""
    try:
        archive = pack_directory(directory)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    endpoint = f"/api/v1/skills/{skill_id}/revisions" if skill_id else "/api/v1/skills/import"
    with client() as http:
        show(
            http.post(
                endpoint,
                files={"file": ("skill.zip", archive, "application/zip")},
                data={"namespace": namespace, "tags": tags, "source": source},
            )
        )


@app.command("list")
def list_skills(namespace: str | None = None, offset: int = 0):
    """List current skill revisions."""
    with client() as http:
        show(
            http.get(
                "/api/v1/skills",
                params={"offset": offset, **({"namespace": namespace} if namespace else {})},
            )
        )


@app.command()
def search(
    query: str, mode: str = "hybrid", namespace: str | None = None, limit: int = 5, tags: str = ""
):
    """Find skills with keyword, semantic or hybrid search."""
    with client() as http:
        show(
            http.post(
                "/api/v1/search",
                json={
                    "query": query,
                    "mode": mode,
                    "namespace": namespace,
                    "limit": limit,
                    "tags": [tag.strip() for tag in tags.split(",") if tag.strip()],
                },
            )
        )


@app.command()
def export(skill_id: str, revision: int, output: Path):
    """Download an immutable skill revision as a ZIP package."""
    if output.exists():
        raise typer.BadParameter("Output already exists; choose a new filename")
    with client() as http:
        response = http.get(f"/api/v1/skills/{skill_id}/revisions/{revision}/package")
        if response.is_error:
            show(response)
        output.write_bytes(response.content)
        typer.echo(str(output))


@app.command()
def reindex():
    """Rebuild all semantic embeddings using the configured model."""
    with client() as http:
        show(http.post("/api/v1/admin/reindex"))
