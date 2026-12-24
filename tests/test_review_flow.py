"""API lifecycle regression tests using a temporary run root."""

import time

from blackbox import workspace
from blackbox.protocol import Run
from fastapi.testclient import TestClient


def test_review_lifecycle(tmp_path, monkeypatch):
    monkeypatch.setattr(workspace, "WORK", tmp_path)
    monkeypatch.setattr(workspace, "Run", lambda *a, **kw: Run(*a, **kw, root=tmp_path))

    def fake_pipeline(run, paths, finish=False):
        run.stage("starting")
        while not (run.path / "cancel").exists():
            if time.time() - run.meta["started"] > 5:
                raise TimeoutError()
            time.sleep(0.01)
        run.stage("cancelled")

    monkeypatch.setattr(workspace, "pipeline", fake_pipeline)
    c = TestClient(workspace.create_app(), headers={"X-BlackBox": "local"})
    uid = c.post("/api/runs", data={"arm": "B", "title": "Offline"}).json()["id"]
    url = "/api/runs/" + uid
    assert c.get(url).json()["active"]
    assert c.delete(url).status_code == 409
    assert c.post(url + "/cancel").is_success
    stream = c.get(url + "/events").text
    assert "cancelled" in stream
    cursor = int(stream.split("id: ")[-1].splitlines()[0])
    assert "cancelled" not in c.get(url + "/events", headers={"Last-Event-ID": str(cursor)}).text
    assert c.get(url).json()["meta"]["title"] == "Offline"
    other = Run("A", root=tmp_path)
    assert c.delete(url).is_success
    assert c.get(url).status_code == 404 and other.path.exists()


def test_extended_settings_offline_transport(tmp_path, monkeypatch):
    from blackbox.protocol import BRIEF, contract, digest

    monkeypatch.setattr(workspace, "WORK", tmp_path)
    monkeypatch.setattr(workspace, "Run", lambda *a, **kw: Run(*a, **kw, root=tmp_path))
    monkeypatch.setenv("BLACKBOX_ALLOW_LIVE", "1")
    monkeypatch.setenv("OPENAI_API_KEY", "fake")
    captured = []
    monkeypatch.setattr(workspace, "schedule", lambda run: captured.append(run) or {"id": run.id})
    c = TestClient(workspace.create_app(), headers={"X-BlackBox": "local"})
    options = dict(arm="A", budget=2000, extended=True, sampled=True)
    assert c.post("/api/runs", data=options).status_code == 422
    assert c.post("/api/runs", data=dict(options, live=True, approved=True)).is_success
    (run,) = captured
    assert run.meta["prompt_version"] == "2-sampled" and run.meta["extended"]
    assert run.meta["inputs"]["brief"] == digest((BRIEF + contract(run)).encode())
    assert c.get("/api/config").json()["budget"]["available_cents"] == 2000
