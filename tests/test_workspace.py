from fastapi.testclient import TestClient
from blackbox.workspace import create_app


def test_local_only():
    c = TestClient(create_app())
    assert c.post("/api/runs", data={"arm": "A"}).status_code == 403
    c.headers.update({"X-BlackBox": "local"})
    assert c.post("/api/runs", data={"arm": "B", "live": "true"}).status_code == 422
    assert c.get("/api/runs/private").status_code == 404
