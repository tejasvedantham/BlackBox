"""Additional 110 sealed workflows, kept separate from the 40 pilot scenarios."""

from .pilot import person, item, order, SNAP

RULES = {
    "review": ("follow-up", "Review when pre-discount subtotal exceeds 500000 cents"),
    "roles": ("visible", "Manager cannot approve own submission"),
    "reject": ("visible", "Rejection restores reservation"),
    "invoice": ("visible", "Finance invoices confirmed orders only once"),
    "remit": ("visible", "Finance posts positive payments through outstanding amount"),
    "balance": ("visible", "Receipts and unpaid balances reconcile with invoices"),
    "reports": (
        "follow-up",
        "Confirmed sales include invoiced orders and exclude pending/cancelled",
    ),
}


def cases():
    result = []

    def add(rule, price, *actions, tier="Standard", owner="sales"):
        op, d = order()
        steps = [
            person(tier),
            item(price),
            (op, dict(**d, actor=owner)),
            *actions,
            SNAP,
            ("report", {}),
        ]
        result.append(
            dict(
                id=f"E{len(result) + 1:03}",
                group=rule,
                rule=rule,
                visibility=RULES[rule][0],
                steps=steps,
            )
        )

    def action(op, role="manager"):
        return (op, dict(id="$first", actor=role))

    def pay(amount, actor="finance"):
        return ("pay", dict(id="$invoice", actor=actor, amount=amount))

    approve = action("approve")
    reject = action("reject")
    invoice = action("invoice", "finance")
    cancel = action("cancel", "sales")
    for price in [499999, 500000, 500001, 525000, 671023]:
        for tier in ["Standard", "Silver", "Gold"]:
            add("review", price, approve, invoice, tier=tier)
    for role in ["sales", "manager", "finance"]:
        for op in ["approve", "reject", "invoice", "cancel", "pay"]:
            add("roles", 513217, action(op, role) if op != "pay" else pay(5, role), owner="manager")
    for price in [551755, 625330, 899912]:
        for flow in [
            [reject],
            [reject, reject],
            [reject, approve],
            [reject, cancel],
            [reject, order(1200)],
        ]:
            add("reject", price, *flow)
    for price in [5013, 85559, 235601, 617232]:
        for flow in [
            [invoice],
            [invoice, invoice],
            [cancel, invoice],
            [invoice, cancel],
            [action("invoice", "sales")],
        ]:
            add("invoice", price, *flow)
    for amount in [-1, 0, 1, 800, 10824, 10825, 10826]:
        for role in ["sales", "manager", "finance"]:
            add("remit", 10000, invoice, pay(amount, role))
    for amount in [100, 4598, 10824, 10825]:
        for second in [10825 - amount, 10826 - amount, 7]:
            add("balance", 10000, invoice, pay(amount), pay(second))
    for price in [18761, 534876]:
        for flow in [
            [cancel],
            [approve],
            [reject],
            [invoice, pay(1000)],
            [approve, invoice, pay(121)],
            [order(), cancel],
        ]:
            add("reports", price, *flow)
    return result
