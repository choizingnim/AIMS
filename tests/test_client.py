from sbms.client import client


def test_no_empty_bearer_header(monkeypatch):
    monkeypatch.delenv("SBMS_API_KEY", raising=False)
    with client() as http:
        assert "Authorization" not in http.headers
    monkeypatch.setenv("SBMS_API_KEY", "test-key")
    with client() as http:
        assert http.headers["Authorization"] == "Bearer test-key"
