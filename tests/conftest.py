import io
import os
import zipfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from sbms.config import Settings
from sbms.main import create_app
from sbms.models import Base


class TestEmbeddings:
    """Small deterministic fixture, used only by tests; production uses real embeddings."""

    enabled = True
    fingerprint = "test:fixture"

    def encode(self, texts):
        import numpy as np

        vectors = []
        for value in texts:
            value = value.lower()
            vector = np.array(
                [
                    1.0 + 5 * ("pdf" in value or "表格" in value),
                    1.0 + 5 * ("chart" in value or "绘图" in value),
                    1.0 + 5 * ("translate" in value or "翻译" in value),
                ]
            )
            vectors.append((vector / np.linalg.norm(vector)).tolist())
        return vectors


def package(
    name="pdf-tables", description="Extract PDF tables 提取表格", body="Read tables.", extra=None
):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "SKILL.md", f"---\nname: {name}\ndescription: {description}\n---\n{body}\n"
        )
        archive.writestr("references/guide.md", "Resource preserved unchanged.")
        for path, data in (extra or {}).items():
            archive.writestr(path, data)
    return stream.getvalue()


@pytest.fixture
def client(tmp_path):
    database = os.getenv("SBMS_TEST_DATABASE_URL") or f"sqlite:///{tmp_path}/test.db"
    if not database.startswith("sqlite"):
        # Never drop tables in a database not explicitly dedicated to this test suite.
        assert database.rsplit("/", 1)[-1] == "sbms_test"
        engine = create_engine(database)
        with engine.begin() as connection:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            Base.metadata.drop_all(connection)
        engine.dispose()
    settings = Settings(database_url=database, data_dir=tmp_path, api_key="", _env_file=None)
    with TestClient(create_app(settings, TestEmbeddings())) as client:
        yield client


def upload(client, data=None, namespace="default", tags="pdf,research", skill_id=None):
    endpoint = f"/api/v1/skills/{skill_id}/revisions" if skill_id else "/api/v1/skills/import"
    return client.post(
        endpoint,
        files={"file": ("skill.zip", data or package(), "application/zip")},
        data={"namespace": namespace, "tags": tags, "source": "fixture"},
    )
