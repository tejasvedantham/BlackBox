from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from meridian import Store

from evaluation.pilot import cases, item, order, person
from evaluation.seal import reference, seal


def test_pilot(tmp_path):
    assert list(Counter(c["group"] for c in cases()).values()) == [6, 8, 8, 6, 8, 4]
    assert len(seal(tmp_path / "seal.json")) == 64


def test_mutant(monkeypatch):
    orig = reference(cases())
    monkeypatch.setattr("meridian.percent", lambda x, y: 0)
    other = reference(cases())
    assert all(orig[c["id"]] != other[c["id"]] for c in cases() if c["group"] == "discount")


def test_lifecycle(tmp_path):
    def run(step):
        return Store(tmp_path / "test").call(step[0], **step[1])

    run(person())
    run(item(120000, stock=1))
    assert run(order(1, Y=2)) == {"error": "missing"}
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(run, [order()] * 4))
    assert results.count({"error": "stock"}) == 3
    success = next(r for r in results if "id" in r)
    assert (success["discount"], success["tax"], success["total"]) == (15240, 8643, 113403)
    assert run(item(stock=0)) == {"error": "stock"}
    assert run(("cancel", {"id": success["id"]}))["status"] == "Cancelled"
    assert run(("snapshot", {}))["products"][0]["available"] == 1
