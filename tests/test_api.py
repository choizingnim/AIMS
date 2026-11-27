import io
import zipfile

from fastapi.testclient import TestClient

from sbms.config import Settings
from sbms.main import create_app
from tests.conftest import TestEmbeddings, package, upload


def test_health_and_empty_library(client):
    assert client.get("/health").json()["version"] == "0.3.0"
    assert client.get("/api/v1/skills").json()["total"] == 0
    assert client.get("/").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_import_export_and_resources(client):
    response = upload(client)
    assert response.status_code == 201, response.text
    skill = response.json()
    detail = client.get(f"/api/v1/skills/{skill['id']}/revisions/1").json()
    assert "Read tables." in detail["instructions"]
    assert detail["files"] == ["SKILL.md", "references/guide.md"]
    data = client.get(detail["download_url"])
    with zipfile.ZipFile(io.BytesIO(data.content)) as archive:
        assert archive.read("references/guide.md") == b"Resource preserved unchanged."
    path = f"/api/v1/skills/{skill['id']}/revisions/1/files"
    assert client.get(path, params={"path": "references/guide.md"}).status_code == 200
    assert client.get(path, params={"path": "../../etc/passwd"}).status_code == 404
    assert upload(client).status_code == 409


def test_immutable_versions_rollback_and_next_number(client):
    skill = upload(client).json()
    sid = skill["id"]
    response = upload(client, package(body="New instructions."), skill_id=sid)
    assert response.status_code == 201
    assert response.json()["revision"] == 2
    assert response.json()["digest"] != skill["digest"]
    assert "Read tables." in client.get(f"/api/v1/skills/{sid}/revisions/1").json()["instructions"]
    assert client.patch(f"/api/v1/skills/{sid}", json={"current_revision": 1}).status_code == 200
    assert "Read tables." in client.get(f"/api/v1/skills/{sid}").json()["instructions"]
    assert upload(client, package(body="Third."), skill_id=sid).json()["revision"] == 3
    assert client.patch(f"/api/v1/skills/{sid}", json={"current_revision": 99}).status_code == 404
    assert upload(client, package(name="renamed"), skill_id=sid).status_code == 422


def test_status_filters_delete_restore(client):
    sid = upload(client).json()["id"]
    for status in ("disabled", "deprecated"):
        assert client.patch(f"/api/v1/skills/{sid}", json={"status": status}).status_code == 200
        assert client.post("/api/v1/search", json={"query": "PDF"}).json()["results"] == []
    assert client.delete(f"/api/v1/skills/{sid}").status_code == 204
    assert client.get("/api/v1/skills").json()["total"] == 0
    assert client.get("/api/v1/skills?status=deleted").json()["total"] == 1
    assert upload(client, skill_id=sid).status_code == 409
    assert client.patch(f"/api/v1/skills/{sid}", json={"status": "active"}).status_code == 200
    assert len(client.post("/api/v1/search", json={"query": "PDF"}).json()["results"]) == 1


def test_search_modes_filters_and_revision_selection(client):
    target = upload(client, namespace="research", tags="pdf,finance").json()
    upload(client, namespace="private", tags="pdf,finance")
    upload(
        client,
        package(name="chart-maker", description="Draw charts 绘图"),
        namespace="research",
        tags="chart",
    )
    for mode in ("keyword", "semantic", "hybrid"):
        response = client.post(
            "/api/v1/search",
            json={
                "query": "提取表格 PDF",
                "mode": mode,
                "namespace": "research",
                "tags": ["pdf", "finance"],
                "limit": 5,
            },
        )
        assert response.status_code == 200, response.text
        result = response.json()["results"]
        assert len(result) == 1 and result[0]["skill_id"] == target["id"]
        assert result[0]["score"] > 0
    upload(client, package(description="Translate prose 翻译文本"), skill_id=target["id"])
    result = client.post(
        "/api/v1/search", json={"query": "翻译", "mode": "keyword", "namespace": "research"}
    ).json()["results"]
    assert result[0]["revision"] == 2
    result = client.post("/api/v1/search", json={"query": "zzzznonexistent", "mode": "keyword"})
    assert result.json()["results"] == []


def test_search_validation_and_pagination(client):
    upload(client)
    assert client.post("/api/v1/search", json={"query": "  "}).status_code == 422
    assert client.post("/api/v1/search", json={"query": "PDF", "limit": 101}).status_code == 422
    assert client.post("/api/v1/search", json={"query": "PDF", "mode": "bogus"}).status_code == 422
    result = client.get("/api/v1/skills?limit=1&offset=1").json()
    assert result["total"] == 1 and result["items"] == []
    assert upload(client, namespace="../bad").status_code == 422


def test_reindex_and_model_change(client):
    upload(client)
    response = client.post("/api/v1/admin/reindex")
    assert response.status_code == 200
    assert response.json()["indexed_revisions"] == 1


def test_authentication_covers_reads_writes_and_downloads(tmp_path):
    settings = Settings(
        database_url=f"sqlite:///{tmp_path}/auth.db",
        data_dir=tmp_path,
        api_key="unit-test-key",
        _env_file=None,
    )
    with TestClient(create_app(settings, TestEmbeddings())) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/api/v1/skills").status_code == 401
        assert upload(client).status_code == 401
        assert client.post("/api/v1/admin/reindex").status_code == 401
        assert client.get("/api/v1/skills/id/revisions/1/package").status_code == 401
        client.headers["Authorization"] = "Bearer unit-test-key"
        assert upload(client).status_code == 201


def test_keyword_only_mode_and_explicit_semantic_failure(tmp_path):
    settings = Settings(
        database_url=f"sqlite:///{tmp_path}/offline.db",
        data_dir=tmp_path,
        embedding_provider="none",
        _env_file=None,
    )
    with TestClient(create_app(settings)) as client:
        assert upload(client).status_code == 201
        assert client.post("/api/v1/search", json={"query": "PDF", "mode": "keyword"}).json()[
            "results"
        ]
        assert (
            client.post("/api/v1/search", json={"query": "PDF", "mode": "semantic"}).status_code
            == 503
        )
        assert client.post("/api/v1/admin/reindex").status_code == 409


def test_failed_embedding_does_not_leave_partial_skill(tmp_path):
    class FailingEmbeddings(TestEmbeddings):
        def encode(self, texts):
            raise RuntimeError("Provider unavailable")

    settings = Settings(
        database_url=f"sqlite:///{tmp_path}/failed.db", data_dir=tmp_path, _env_file=None
    )
    with TestClient(create_app(settings, FailingEmbeddings())) as client:
        assert upload(client).status_code == 503
        assert client.get("/api/v1/skills").json()["total"] == 0


def test_department_lists_search_and_import_scope(client):
    from sbms.departments import DEPARTMENTS

    expected = {}
    for department in DEPARTMENTS:
        response = upload(client, package(name="shared-skill"), namespace=department)
        assert response.status_code == 201
        expected[department] = response.json()["id"]
        assert response.json()["department"] == department

    for department in DEPARTMENTS:
        result = client.get("/api/v1/skills", params={"department": department}).json()
        assert result["total"] == 1
        assert [item["id"] for item in result["items"]] == [expected[department]]
        for mode in ("keyword", "semantic", "hybrid"):
            response = client.post(
                "/api/v1/search",
                json={"query": "PDF", "department": department, "mode": mode},
            )
            assert response.status_code == 200
            assert [item["skill_id"] for item in response.json()["results"]] == [
                expected[department]
            ]
        assert client.get(f"/skills/{department}").status_code == 200

    other = upload(client, package(name="second-skill"), namespace="finance").json()
    page = client.get(
        "/api/v1/skills", params={"department": "finance", "limit": 1, "offset": 1}
    ).json()
    assert page["total"] == 2 and page["items"][0]["id"] == expected["finance"]
    client.delete(f"/api/v1/skills/{other['id']}")
    assert client.get("/api/v1/skills?department=finance").json()["total"] == 1
    assert client.get("/api/v1/skills?department=missing").status_code == 422
    assert (
        client.post("/api/v1/search", json={"query": "PDF", "department": "missing"}).status_code
        == 422
    )
    assert client.get("/skills/missing").status_code == 404


def test_legacy_demo_department_grouping_preserves_packages(client):
    from sbms.departments import DEMO_DEPARTMENTS

    originals = {}
    for name, department in DEMO_DEPARTMENTS.items():
        skill = upload(client, package(name=name), namespace="demo").json()
        assert skill["department"] == department
        originals[skill["id"]] = skill
    listed = []
    for department in set(DEMO_DEPARTMENTS.values()):
        items = client.get("/api/v1/skills", params={"department": department}).json()["items"]
        for skill in items:
            assert skill["namespace"] == "demo"
            assert skill["digest"] == originals[skill["id"]]["digest"]
        listed.extend(skill["id"] for skill in items)
    assert len(listed) == len(set(listed)) == len(originals)
    assert set(listed) == set(originals)
    # An explicit departmental namespace overrides a bundled demo's name.
    moved = upload(client, package(name="code-review"), namespace="sales").json()
    assert moved["department"] == "sales"


def test_skill_detail_page_direct_navigation(client):
    skill = upload(client, namespace="development").json()
    response = client.get(f"/skills/development/{skill['id']}")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert client.get(f"/api/v1/skills/{skill['id']}").json()["name"] == skill["name"]
    assert client.get(f"/skills/missing/{skill['id']}").status_code == 404
