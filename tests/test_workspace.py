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


def test_settings_never_send_key_or_probe_automatically(monkeypatch, tmp_path):
    import openai
    from blackbox import workspace

    monkeypatch.setattr(workspace, "WORK", tmp_path)
    monkeypatch.setenv("OPENAI_API_KEY", "offline-test-placeholder")
    calls = []

    class FakeClient:
        def __init__(self, **kwargs):
            calls.append(kwargs["api_key"])
            self.models = self

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def retrieve(self, model):
            assert model == workspace.MODEL

    monkeypatch.setattr(openai, "OpenAI", FakeClient)
    c = TestClient(create_app(), headers={"X-BlackBox": "local"})
    assert c.get("/api/config").json()["key_present"] is None
    assert c.post("/api/config/check").status_code == 403
    monkeypatch.setenv("BLACKBOX_ALLOW_LIVE", "1")
    settings = c.get("/api/config")
    assert settings.json()["key_present"] and "offline-test-placeholder" not in settings.text
    assert not calls
    assert c.post("/api/config/check").json()["status"] == "Available to this key"
    assert calls == ["offline-test-placeholder"]
    monkeypatch.delenv("OPENAI_API_KEY")
    assert c.post("/api/config/check").status_code == 422
    assert len(calls) == 1


def test_pilot_sample_requires_approval(monkeypatch, tmp_path):
    from blackbox import workspace
    from blackbox.protocol import ROOT, Run

    monkeypatch.setattr(workspace, "Run", lambda *a, **kw: Run(*a, **kw, root=tmp_path))
    monkeypatch.setattr(workspace, "schedule", lambda run: {"id": run.id})
    monkeypatch.setenv("BLACKBOX_ALLOW_LIVE", "1")
    monkeypatch.setenv("OPENAI_API_KEY", "fake")
    c = TestClient(create_app(), headers={"X-BlackBox": "local"})
    data = dict(arm="B", live=True, budget=2000, sample=True)
    assert c.post("/api/runs", data=data).status_code == 422
    data["approved"] = True
    assert c.post("/api/runs", data=dict(data, extended=True)).status_code == 422
    assert c.post("/api/runs", data=dict(data, arm="A")).status_code == 422
    uid = c.post("/api/runs", data=data).json()["id"]
    assert (tmp_path / uid / "source-0.mp4").read_bytes() == (
        ROOT / "examples/samples/pilot.mp4"
    ).read_bytes()
