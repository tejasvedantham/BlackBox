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
