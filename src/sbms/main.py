import logging
import re
import secrets
import zipfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from sbms import __version__
from sbms.config import Settings
from sbms.database import create_database
from sbms.departments import DEPARTMENTS, Department, department_filter, department_for_skill
from sbms.embeddings import Embeddings
from sbms.models import Revision, RevisionTag, Skill
from sbms.packages import parse_package, save_package
from sbms.schemas import SearchRequest, SkillPatch
from sbms.search import search, tokenize

log = logging.getLogger("sbms")


def create_app(settings: Settings | None = None, embedder=None) -> FastAPI:
    settings = settings or Settings()
    embedder = embedder or Embeddings(settings)

    @asynccontextmanager
    async def lifespan(app):
        engine, factory = create_database(settings)
        app.state.engine, app.state.sessions = engine, factory
        yield
        engine.dispose()

    app = FastAPI(
        title="AIMS",
        version=__version__,
        lifespan=lifespan,
        description="Versioned skill storage and hybrid retrieval. Skills are never executed.",
    )
    app.state.settings = settings
    bearer = HTTPBearer(auto_error=False)

    def authorize(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
        if settings.api_key and (
            credentials is None
            or not secrets.compare_digest(credentials.credentials, settings.api_key)
        ):
            raise HTTPException(
                401, "A valid bearer API key is required", headers={"WWW-Authenticate": "Bearer"}
            )

    def session():
        with app.state.sessions() as db:
            yield db

    DB = Annotated[object, Depends(session)]
    protected = [Depends(authorize)]

    def get_skill(db, skill_id):
        skill = db.get(Skill, skill_id)
        if skill is None:
            raise HTTPException(404, "Skill not found")
        return skill

    def get_revision(db, skill_id, number):
        revision = db.scalar(
            select(Revision).where(Revision.skill_id == skill_id, Revision.number == number)
        )
        if revision is None:
            raise HTTPException(404, "Revision not found")
        return revision

    def summary(skill, revision):
        return {
            "id": skill.id,
            "name": skill.name,
            "namespace": skill.namespace,
            "department": department_for_skill(skill),
            "status": skill.status,
            "current_revision": skill.current_revision,
            "revision": revision.number,
            "description": revision.description,
            "tags": revision.tags,
            "digest": revision.digest,
            "source": revision.source,
            "created_at": revision.created_at,
            "metadata": revision.metadata_json,
        }

    def embed(texts):
        try:
            return embedder.encode(texts)
        except Exception as exc:
            log.exception("Embedding provider failed")
            raise HTTPException(
                503,
                "Embedding provider unavailable. Check server configuration "
                "and model access; keyword search remains available.",
            ) from exc

    def insert_revision(db, skill, package, tags, source, number):
        vectors = embed([f"{package.name}\n{package.description}"]) if embedder.enabled else [None]
        save_package(package, settings)
        revision = Revision(
            skill_id=skill.id,
            number=number,
            description=package.description,
            instructions=package.instructions,
            metadata_json=package.metadata,
            tags=tags,
            source=source,
            digest=package.digest,
            search_text=" ".join(
                tokenize(
                    f"{package.name} {package.description} {' '.join(tags)} {package.instructions}"
                )
            ),
            embedding=vectors[0],
            embedding_model=embedder.fingerprint if embedder.enabled else None,
        )
        db.add(revision)
        db.flush()
        db.add_all([RevisionTag(revision_id=revision.id, tag=tag) for tag in tags])
        if db.bind.dialect.name == "sqlite":
            db.execute(
                text("INSERT INTO skill_fts(revision_id, search_text) VALUES (:id, :text)"),
                {"id": revision.id, "text": revision.search_text},
            )
        skill.current_revision = number
        return revision

    def validate_upload(file, namespace, tags, source):
        if not re.fullmatch(r"[a-z0-9]+(?:[-_][a-z0-9]+)*", namespace) or len(namespace) > 64:
            raise HTTPException(422, "Invalid namespace: use lowercase letters, digits, - or _")
        parsed_tags = list(dict.fromkeys(tag.strip() for tag in tags.split(",") if tag.strip()))
        if len(parsed_tags) > 20 or any(len(tag) > 64 for tag in parsed_tags):
            raise HTTPException(422, "At most 20 tags, each at most 64 characters")
        if source and len(source) > 2048:
            raise HTTPException(422, "source must not exceed 2048 characters")
        data = file.file.read(settings.max_upload_bytes + 1)
        try:
            return parse_package(data, settings), parsed_tags
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get("/health")
    def health(db: DB):
        db.execute(text("SELECT 1"))
        return {
            "status": "ok",
            "version": __version__,
            "database": db.bind.dialect.name,
            "embedding_provider": settings.embedding_provider,
            "authentication": bool(settings.api_key),
        }

    @app.post("/api/v1/skills/import", status_code=201, dependencies=protected)
    def import_skill(
        db: DB,
        file: UploadFile = File(...),
        namespace: str = Form("default"),
        tags: str = Form(""),
        source: str | None = Form(None),
    ):
        package, parsed_tags = validate_upload(file, namespace, tags, source)
        if db.scalar(
            select(Skill.id).where(Skill.namespace == namespace, Skill.name == package.name)
        ):
            raise HTTPException(409, "Skill already exists; upload a new revision instead")
        skill = Skill(namespace=namespace, name=package.name)
        db.add(skill)
        try:
            db.flush()
            revision = insert_revision(db, skill, package, parsed_tags, source, 1)
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(409, "Concurrent import conflict; refresh and retry") from exc
        return summary(skill, revision)

    @app.post("/api/v1/skills/{skill_id}/revisions", status_code=201, dependencies=protected)
    def new_revision(
        skill_id: str,
        db: DB,
        file: UploadFile = File(...),
        tags: str = Form(""),
        source: str | None = Form(None),
    ):
        skill = get_skill(db, skill_id)
        package, parsed_tags = validate_upload(file, skill.namespace, tags, source)
        if package.name != skill.name:
            raise HTTPException(422, "A revision cannot change the skill name")
        if skill.status == "deleted":
            raise HTTPException(409, "Restore this skill before adding a revision")
        number = (
            db.scalar(select(func.max(Revision.number)).where(Revision.skill_id == skill_id)) + 1
        )
        try:
            revision = insert_revision(db, skill, package, parsed_tags, source, number)
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(409, "Concurrent revision conflict; refresh and retry") from exc
        return summary(skill, revision)

    @app.get("/api/v1/skills", dependencies=protected)
    def list_skills(
        db: DB,
        namespace: str | None = None,
        department: Department | None = None,
        status: str | None = None,
        limit: int = Query(50, ge=1, le=200),
        offset: int = Query(0, ge=0),
    ):
        statement = (
            select(Skill, Revision)
            .join(Revision, Skill.id == Revision.skill_id)
            .where(Skill.current_revision == Revision.number)
        )
        if namespace:
            statement = statement.where(Skill.namespace == namespace)
        if department:
            statement = statement.where(department_filter(department))
        statement = statement.where(Skill.status == status if status else Skill.status != "deleted")
        count = db.scalar(select(func.count()).select_from(statement.subquery()))
        rows = db.execute(
            statement.order_by(Skill.namespace, Skill.name).limit(limit).offset(offset)
        )
        return {
            "items": [summary(s, r) for s, r in rows],
            "total": count,
            "limit": limit,
            "offset": offset,
        }

    @app.get("/api/v1/skills/{skill_id}", dependencies=protected)
    def detail(skill_id: str, db: DB):
        skill = get_skill(db, skill_id)
        revision = get_revision(db, skill_id, skill.current_revision)
        return {**summary(skill, revision), "instructions": revision.instructions}

    @app.patch("/api/v1/skills/{skill_id}", dependencies=protected)
    def update_skill(skill_id: str, patch: SkillPatch, db: DB):
        skill = get_skill(db, skill_id)
        if patch.current_revision is not None:
            get_revision(db, skill_id, patch.current_revision)
            skill.current_revision = patch.current_revision
        if patch.status is not None:
            skill.status = patch.status
        db.commit()
        return summary(skill, get_revision(db, skill_id, skill.current_revision))

    @app.delete("/api/v1/skills/{skill_id}", status_code=204, dependencies=protected)
    def delete_skill(skill_id: str, db: DB):
        skill = get_skill(db, skill_id)
        skill.status = "deleted"
        db.commit()
        return Response(status_code=204)

    @app.get("/api/v1/skills/{skill_id}/revisions", dependencies=protected)
    def revisions(skill_id: str, db: DB):
        skill = get_skill(db, skill_id)
        return {
            "items": [
                summary(skill, rev)
                for rev in db.scalars(
                    select(Revision)
                    .where(Revision.skill_id == skill_id)
                    .order_by(Revision.number.desc())
                )
            ]
        }

    @app.get("/api/v1/skills/{skill_id}/revisions/{number}", dependencies=protected)
    def load_revision(skill_id: str, number: int, db: DB):
        skill = get_skill(db, skill_id)
        revision = get_revision(db, skill_id, number)
        path = settings.data_dir / "packages" / f"{revision.digest}.zip"
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
        return {
            **summary(skill, revision),
            "instructions": revision.instructions,
            "files": names,
            "download_url": f"/api/v1/skills/{skill_id}/revisions/{number}/package",
        }

    @app.get("/api/v1/skills/{skill_id}/revisions/{number}/package", dependencies=protected)
    def download(skill_id: str, number: int, db: DB):
        skill = get_skill(db, skill_id)
        revision = get_revision(db, skill_id, number)
        path = settings.data_dir / "packages" / f"{revision.digest}.zip"
        return FileResponse(
            path, filename=f"{skill.name}-r{number}.zip", media_type="application/zip"
        )

    @app.get("/api/v1/skills/{skill_id}/revisions/{number}/files", dependencies=protected)
    def resource(skill_id: str, number: int, path: str, db: DB):
        revision = get_revision(db, skill_id, number)
        package = settings.data_dir / "packages" / f"{revision.digest}.zip"
        with zipfile.ZipFile(package) as archive:
            if path not in archive.namelist():
                raise HTTPException(404, "Resource not found")
            body = archive.read(path)
        return Response(
            body,
            media_type="application/octet-stream",
            headers={"Content-Disposition": "attachment", "X-Content-Type-Options": "nosniff"},
        )

    @app.post("/api/v1/search", dependencies=protected)
    def query(request: SearchRequest, db: DB):
        try:
            return search(db, request, embedder)
        except (RuntimeError, ValueError) as exc:
            raise HTTPException(503, str(exc)) from exc
        except Exception as exc:
            log.exception("Search provider failed")
            raise HTTPException(503, "Search provider unavailable; try keyword mode") from exc

    @app.post("/api/v1/admin/reindex", dependencies=protected)
    def reindex(db: DB):
        if not embedder.enabled:
            raise HTTPException(409, "Configure an embedding provider before reindexing")
        rows = list(db.scalars(select(Revision).order_by(Revision.id)))
        # Commit all derived embeddings together so a failed rebuild keeps the previous index.
        for start in range(0, len(rows), 32):
            batch = rows[start : start + 32]
            texts = [f"{db.get(Skill, rev.skill_id).name}\n{rev.description}" for rev in batch]
            vectors = embed(texts)
            for rev, vector in zip(batch, vectors, strict=True):
                rev.embedding, rev.embedding_model = vector, embedder.fingerprint
        db.commit()
        return {"indexed_revisions": len(rows), "embedding_model": embedder.fingerprint}

    static = Path(__file__).parent / "static"
    app.mount("/static", StaticFiles(directory=static), name="static")

    @app.get("/", include_in_schema=False)
    @app.get("/skills", include_in_schema=False)
    @app.get("/mcp", include_in_schema=False)
    @app.get("/agents", include_in_schema=False)
    @app.get("/assets", include_in_schema=False)
    def home():
        return FileResponse(static / "index.html")

    @app.get("/skills/{department}", include_in_schema=False)
    def department_page(department: str):
        if department not in DEPARTMENTS:
            raise HTTPException(404, "Department not found")
        return FileResponse(static / "index.html")

    @app.get("/skills/{department}/{skill_id}", include_in_schema=False)
    def skill_page(department: str, skill_id: str):
        if department not in DEPARTMENTS:
            raise HTTPException(404, "Department not found")
        # Serve the page shell; the protected API resolves skill data in the browser.
        return FileResponse(static / "index.html")

    return app
