import json, tempfile
from pathlib import Path
from meridian import Store
from blackbox.protocol import digest, save, WORK
from .pilot import cases, RULES


def trace(call, steps):
    ids = {}
    replies = []
    for op, d in steps:
        if d.get("id") == "$first":
            d = {**d, "id": next(iter(ids), "unknown")}
        result = call(op, **d)
        if op == "submit" and "id" in result:
            ids[result["id"]] = f"order-{len(ids) + 1}"
        if op in ("submit", "cancel") and "id" in result:
            result = {**result, "id": ids.get(result["id"], "unknown")}
        if op == "snapshot" and "orders" in result:
            result["orders"] = sorted(
                [{**row, "id": ids.get(row["id"], "unknown")} for row in result["orders"]],
                key=lambda row: row["id"],
            )
        replies.append(result)
    return replies


def reference(scenarios):
    with tempfile.TemporaryDirectory() as tmp:
        return {
            case["id"]: trace(Store(Path(tmp) / case["id"]).call, case["steps"])
            for case in scenarios
        }


def seal(target):
    scenarios = cases()
    expected = reference(scenarios)
    if expected != reference(scenarios):
        raise RuntimeError("Reset changed results")
    payload = json.loads(
        json.dumps(dict(version=1, rules=RULES, cases=scenarios, expected=expected))
    )
    if target.exists() and json.loads(target.read_text()) != payload:
        raise ValueError("Seal changed. Version the suite first.")
    if not target.exists():
        target.parent.mkdir(exist_ok=True, parents=True)
        save(target, payload)
        target.chmod(0o400)
    return digest(target.read_bytes())


if __name__ == "__main__":
    print(seal(WORK / "private" / "pilot-v1.json"))
