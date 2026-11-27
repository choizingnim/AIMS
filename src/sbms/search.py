import re

import numpy as np
from sqlalchemy import select, text

from sbms.departments import department_filter, department_for_skill
from sbms.models import Revision, RevisionTag, Skill
from sbms.schemas import SearchRequest


def tokenize(value: str) -> list[str]:
    """Latin words plus CJK characters and bigrams; no external segmentation service."""
    words = re.findall(r"[a-z0-9_]+", value.lower())
    for run in re.findall(r"[\u3400-\u9fff]+", value):
        words.extend(run)
        words.extend(run[i : i + 2] for i in range(len(run) - 1))
    return words


def eligible(request: SearchRequest):
    statement = (
        select(Skill, Revision)
        .join(Revision, Revision.skill_id == Skill.id)
        .where(
            Skill.status == "active",
            Revision.number == Skill.current_revision,
        )
    )
    if request.namespace:
        statement = statement.where(Skill.namespace == request.namespace)
    if request.department:
        statement = statement.where(department_filter(request.department))
    for tag in request.tags:
        statement = statement.where(
            select(RevisionTag.revision_id)
            .where(
                RevisionTag.revision_id == Revision.id,
                RevisionTag.tag == tag,
            )
            .exists()
        )
    return statement


def search(session, request: SearchRequest, embedder):
    statement = eligible(request)
    records = {revision.id: (skill, revision) for skill, revision in session.execute(statement)}
    keyword, semantic = [], []
    candidates = max(100, request.limit * 5)
    terms = list(dict.fromkeys(tokenize(request.query)))[:128]
    if request.mode in {"keyword", "hybrid"} and terms:
        if session.bind.dialect.name == "postgresql":
            rows = session.execute(
                text(
                    "SELECT id, ts_rank_cd(to_tsvector('simple', search_text), "
                    "to_tsquery('simple', :q)) AS score FROM revisions "
                    "WHERE to_tsvector('simple', search_text) @@ to_tsquery('simple', :q) "
                    "ORDER BY score DESC, id"
                ),
                {"q": " | ".join(terms)},
            )
        else:
            rows = session.execute(
                text(
                    "SELECT revision_id, -bm25(skill_fts) AS score FROM skill_fts "
                    "WHERE skill_fts MATCH :q ORDER BY score DESC, revision_id"
                ),
                {"q": " OR ".join(f'"{term}"' for term in terms)},
            )
        keyword = [(key, float(score)) for key, score in rows if key in records][:candidates]
    if request.mode in {"semantic", "hybrid"}:
        vector = embedder.encode([request.query])[0]
        matching = {
            key: row
            for key, row in records.items()
            if row[1].embedding_model == embedder.fingerprint and row[1].embedding is not None
        }
        if any(len(row[1].embedding) != len(vector) for row in matching.values()):
            raise RuntimeError("Embedding dimensions changed; reindex the library")
        if session.bind.dialect.name == "postgresql":
            distance = Revision.embedding.cosine_distance(vector)
            query = (
                statement.add_columns(distance.label("distance"))
                .where(
                    Revision.embedding_model == embedder.fingerprint,
                    Revision.embedding.is_not(None),
                )
                .order_by(distance, Revision.id)
                .limit(candidates)
            )
            semantic = [(rev.id, 1 - float(dist)) for _, rev, dist in session.execute(query)]
        else:
            semantic = sorted(
                [(key, float(np.dot(vector, row[1].embedding))) for key, row in matching.items()],
                key=lambda item: (-item[1], item[0]),
            )[:candidates]
    scores = {}
    if request.mode == "hybrid":
        for ranking in (keyword, semantic):
            for rank, (key, _) in enumerate(ranking, 1):
                scores[key] = scores.get(key, 0) + 1 / (60 + rank)
    else:
        scores = dict(keyword if request.mode == "keyword" else semantic)
    keyword_scores, semantic_scores = dict(keyword), dict(semantic)
    result = []
    for key in sorted(scores, key=lambda k: (-scores[k], k))[: request.limit]:
        skill, revision = records[key]
        result.append(
            {
                "skill_id": skill.id,
                "namespace": skill.namespace,
                "department": department_for_skill(skill),
                "name": skill.name,
                "revision": revision.number,
                "description": revision.description,
                "tags": revision.tags,
                "score": scores[key],
                "keyword_score": keyword_scores.get(key),
                "semantic_score": semantic_scores.get(key),
                "load_url": f"/api/v1/skills/{skill.id}/revisions/{revision.number}",
                "download_url": f"/api/v1/skills/{skill.id}/revisions/{revision.number}/package",
            }
        )
    indexed = sum(row[1].embedding_model == embedder.fingerprint for row in records.values())
    return {
        "query": request.query,
        "mode": request.mode,
        "results": result,
        "eligible_skills": len(records),
        "semantically_indexed": indexed,
        "embedding_model": embedder.fingerprint if request.mode != "keyword" else None,
        "warnings": ["Some current revisions need reindexing for the configured embedding model"]
        if request.mode != "keyword" and indexed < len(records)
        else [],
    }
