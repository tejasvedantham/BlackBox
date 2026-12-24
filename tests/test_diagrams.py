import pytest
from blackbox.build import fixture
from blackbox.diagrams import Diagram, inspect_backend
from blackbox.workspace import create_app
from fastapi.testclient import TestClient
from pydantic import ValidationError


def test_reflection_is_from_generated_service():
    files = fixture()
    files["service.py"] = files["service.py"].replace('"records"', '"ledger"')
    files["service.py"] += """
with db.begin() as conn:
    conn.exec_driver_sql('CREATE TABLE parent (id INTEGER PRIMARY KEY)')
    conn.exec_driver_sql('CREATE TABLE child (code TEXT REFERENCES parent(id))')
"""
    diagram = inspect_backend(files, {"output_digest": "test-diagrams"})
    tables = {t["name"]: t for t in diagram["tables"]}
    assert tables["child"]["refs"] == [{"from": "code", "table": "parent", "to": "id"}]
    assert [c["name"] for c in tables["ledger"]["columns"] if c["pk"]] == ["kind", "id"]
    assert diagram["routes"][0]["path"] == "/action/{op}"
    submit = next(t for t in diagram["traces"] if t["op"] == "submit")
    assert submit["result"] == "Confirmed"
    assert any(s["kind"] == "insert" and s["name"] == "ledger" for s in submit["steps"])
    assert any(s["kind"] == "call" and s["name"] == "dispatch" for s in submit["steps"])
    assert "Workshop" not in str(diagram)


def test_inspection_requires_local_request_and_frozen_run(tmp_path, monkeypatch):
    monkeypatch.setattr("blackbox.workspace.WORK", tmp_path)
    uid = "a" * 32
    (tmp_path / uid).mkdir()
    (tmp_path / uid / "manifest.json").write_text('{"state":"running"}')
    client = TestClient(create_app())
    path = f"/api/runs/{uid}/diagrams"
    assert client.post(path).status_code == 403
    assert client.post(path, headers={"X-BlackBox": "local"}).status_code == 409
    with pytest.raises(ValidationError):
        Diagram.model_validate({"tables": [], "routes": [], "traces": [{"steps": ["bad"]}]})
