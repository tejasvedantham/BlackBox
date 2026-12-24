"""Optional extended ledger. Legacy pilot instances never enter this module."""

from meridian import apply, require, Rejected


def execute(s, op, d):
    for k in ("invoices", "payments"):
        s.setdefault(k, {})
    actor = d.get("actor", "sales")
    require(actor in ("sales", "manager", "finance"), "permission")
    if op == "snapshot":
        return apply(s, op, d)
    if op == "report":
        invoices = list(s["invoices"].values())
        orders = list(s["orders"].values())
        return dict(
            confirmed=sum(o["total"] for o in orders if o["status"] in ("Confirmed", "Invoiced")),
            pending=sum(o["status"] == "Pending" for o in orders),
            invoiced=sum(i["total"] for i in invoices),
            outstanding=sum(i["balance"] for i in invoices),
            paid=sum(p["amount"] for p in s["payments"].values()),
        )
    if op in ("customer", "product", "submit", "quote"):
        require(actor != "finance" or op == "quote", "permission")
        result = apply(s, op, d)
        if op == "submit":
            result["owner"] = actor
            if result["subtotal"] > 500000:
                result["status"] = "Pending"
        return result
    if op == "pay":
        require(actor == "finance", "permission")
        invoice = s["invoices"].get(d["id"])
        require(invoice, "missing")
        amount = d["amount"]
        require(type(amount) is int and 0 < amount <= invoice["balance"], "invalid")
        invoice["balance"] -= amount
        invoice["status"] = "Partial" if invoice["balance"] else "Paid"
        key = f"PM-{len(s['payments']) + 1}"
        payment = dict(id=key, invoice=invoice["id"], amount=amount)
        s["payments"][key] = payment
        return payment
    if op not in ("approve", "reject", "cancel", "invoice"):
        raise Rejected("unsupported")
    order = s["orders"].get(d["id"])
    require(order, "missing")
    if op == "invoice":
        require(actor == "finance", "permission")
        require(order["status"] == "Confirmed", "state")
        key = f"IN-{len(s['invoices']) + 1}"
        invoice = dict(
            id=key, order=order["id"], total=order["total"], balance=order["total"], status="Open"
        )
        order["status"] = "Invoiced"
        s["invoices"][key] = invoice
        for sku, n in order["lines"].items():
            s["products"][sku]["stock"] -= n
        return invoice
    if op == "cancel":
        require(actor != "finance", "permission")
        require(order["status"] in ("Pending", "Confirmed"), "state")
        order["status"] = "Confirmed"
        return apply(s, "cancel", d)
    require(actor == "manager" and actor != order["owner"], "permission")
    require(order["status"] == "Pending", "state")
    order["status"] = "Confirmed"
    if op == "reject":
        apply(s, "cancel", d)
        order["status"] = "Rejected"
    return order
