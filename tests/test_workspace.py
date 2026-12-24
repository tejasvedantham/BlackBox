from blackbox.workspace import create_app
from fastapi.testclient import TestClient


def test_local_only():
    c = TestClient(create_app())
    assert c.post("/api/runs", data={"arm": "A"}).status_code == 403
    c.headers.update({"X-BlackBox": "local"})
    assert c.post("/api/runs", data={"arm": "B", "live": "true"}).status_code == 422
    assert c.get("/api/runs/private").status_code == 404


def test_live_disabled(monkeypatch):
    monkeypatch.delenv("BLACKBOX_ALLOW_LIVE", raising=False)
    c = TestClient(create_app())
    assert not c.get("/api/config").json()["live"]
    assert (
        c.post(
            "/api/runs",
            data={"arm": "A", "live": "true", "budget": "2500", "approved": "true"},
            headers={"X-BlackBox": "local"},
        ).status_code
        == 403
    )
