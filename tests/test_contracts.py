import pytest
from blackbox.contracts import payloads
from fastapi.testclient import TestClient
from pydantic import ValidationError

from evaluation import bridge


def test_public_inputs():
    pilot = payloads(False)
    assert len(pilot) == 6 and "pay" not in pilot
    assert pilot["submit"](customer="a", lines={"x": 3}).lines == {"x": 3}
    with pytest.raises(ValidationError):
        pilot["quote"](customer="a", lines={"x": True})
    with pytest.raises(ValidationError):
        pilot["snapshot"](actor="sales")


def test_extended_contracts(monkeypatch):
    monkeypatch.setenv("BLACKBOX_EXPORT", "test")
    monkeypatch.setattr(bridge, "frozen", lambda *_: ({}, {"extended": True}))
    monkeypatch.setattr(bridge, "Sandbox", lambda _: None)
    schemas = TestClient(bridge.create_app()).get("/contracts").json()
    assert len(schemas) == 11
    assert schemas["pay"]["properties"]["amount"]["type"] == "integer"
    assert schemas["report"]["properties"]["actor"]["default"] == "sales"
