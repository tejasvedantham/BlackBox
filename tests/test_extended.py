import json

from meridian import Store

from evaluation.pilot import item, order, person
from evaluation.seal import seal


def test_extended(tmp_path):
    store = Store(tmp_path / "ledger", True)
    for op, d in (person(), item(500001), order()):
        row = store.call(op, **d)
    assert row["status"] == "Pending"
    key = row["id"]
    assert store.call("approve", id=key) == dict(error="permission")
    assert store.call("approve", id=key, actor="manager")["status"] == "Confirmed"
    i = store.call("invoice", id=key, actor="finance")
    assert store.call("invoice", id=key, actor="finance") == dict(error="state")
    assert store.call("pay", id=i["id"], actor="finance", amount=100)["amount"] == 100
    assert store.call("report")["outstanding"] == row["total"] - 100
    assert store.call("pay", id=i["id"], actor="finance", amount=i["total"]) == dict(
        error="invalid"
    )
    assert (
        store.call("pay", id=i["id"], actor="finance", amount=i["total"] - 100)["amount"]
        == i["total"] - 100
    )
    assert store.call("report")["outstanding"] == 0


def test_cases(tmp_path):
    path = tmp_path / "seal.json"
    seal(path, True)
    s = json.loads(path.read_text())
    assert len({json.dumps(x["steps"]) for x in s["cases"]}) == 150
    assert len(s["expected"]) == 150
