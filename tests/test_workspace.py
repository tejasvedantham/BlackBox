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


def test_external_dashboard_link(tmp_path, monkeypatch):
    dist = tmp_path / "blackbox-platform/frontend/dist"
    dist.mkdir(parents=True)
    (dist / "index.html").write_text("dashboard")
    monkeypatch.setattr("blackbox.workspace.ROOT", tmp_path)
    c = TestClient(create_app())
    c.headers.update(
        {"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Dest": "document"}
    )
    assert c.get("/").text == "dashboard"
    assert c.get("/api/config").status_code == 403
    assert c.get("/", headers={"Sec-Fetch-Dest": "iframe"}).status_code == 403
    assert c.post("/api/runs", headers={"X-BlackBox": "local"}).status_code == 403
