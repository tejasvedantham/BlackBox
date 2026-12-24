import json
import tempfile
from pathlib import Path

from blackbox.protocol import WORK, digest, save
from meridian import Store

from .pilot import RULES, cases


def trace(call, steps):
    ids = {}
    invoices = {}
    payments = {}
    replies = []
    for op, d in steps:
        if d.get("id") == "$first":
            d = {**d, "id": next(iter(ids), "unknown")}
        if d.get("id") == "$invoice":
            d = {**d, "id": next(iter(invoices), "unknown")}
        result = call(op, **d)
        if op == "invoice" and "id" in result:
            invoices[result["id"]] = f"invoice-{len(invoices) + 1}"
        if op == "pay" and "id" in result:
            payments[result["id"]] = f"payment-{len(payments) + 1}"

        def normalize(row, lookup):
            row = {**row, "id": lookup.get(row["id"], "unknown")}
            if "order" in row:
                row["order"] = ids.get(row["order"], "unknown")
            if "invoice" in row:
                row["invoice"] = invoices.get(row["invoice"], "unknown")
            return row

        if op in ("invoice", "pay") and "id" in result:
            result = normalize(result, invoices if op == "invoice" else payments)
        if op == "snapshot":
            for key, lookup in [("invoices", invoices), ("payments", payments)]:
                if key in result:
                    result[key] = sorted(
                        [normalize(row, lookup) for row in result[key]], key=lambda row: row["id"]
                    )
        if op == "submit" and "id" in result:
            ids[result["id"]] = f"order-{len(ids) + 1}"
        if op in ("submit", "cancel", "approve", "reject") and "id" in result:
            result = {**result, "id": ids.get(result["id"], "unknown")}
        if op == "snapshot" and "orders" in result:
            result["orders"] = sorted(
                [{**row, "id": ids.get(row["id"], "unknown")} for row in result["orders"]],
                key=lambda row: row["id"],
            )
        replies.append(result)
    return replies


def reference(scenarios, extended=False):
    with tempfile.TemporaryDirectory() as tmp:
        return {
            case["id"]: trace(Store(Path(tmp) / case["id"], extended).call, case["steps"])
            for case in scenarios
        }


def seal(target, extended=False):
    from .extended import RULES as extra
    from .extended import cases as additional

    scenarios = cases() + (additional() if extended else [])
    rules = RULES | extra if extended else RULES
    expected = reference(scenarios, extended)
    if expected != reference(scenarios, extended):
        raise RuntimeError("Reset changed results")
    payload = json.loads(
        json.dumps(dict(version=1, rules=rules, cases=scenarios, expected=expected))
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
    print(seal(WORK / "private" / "extended-v1.json", True))
