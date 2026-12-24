# Executed only inside an isolated build.
def test_empty():
    from fastapi.testclient import TestClient
    from service import app

    assert TestClient(app).post("/action/snapshot", json={}).json()["orders"] == []
