"""Evaluator-private scenarios. The runner resolves $first to the service's own order ID."""

RULES = {
    "tier": ("visible", "Gold 10%, Silver 5%, Standard 0%"),
    "bulk": ("follow-up", "Above 100000 cents add 3% on tier-adjusted eligible lines"),
    "studio": ("unobserved", "Studio excluded from bulk base"),
    "round": ("follow-up", "Round each adjustment half up to cents"),
    "tax": ("visible", "825 basis points on discounted subtotal"),
    "reserve": ("visible", "Submit reserves available units, not on-hand stock"),
    "release": ("visible", "Cancel releases exactly once"),
    "stock": ("visible", "Reject oversell atomically"),
    "adjust": ("unobserved", "Stock edits preserve reservations and cannot go below them"),
    "limit": ("unobserved", "At most 999 units per order line"),
}


def person(tier="Gold", name="Delta Supply"):
    return ("customer", dict(id="D", name=name, tier=tier))


def item(price=13579, stock=1200, category="Supply", id="X"):
    return ("product", dict(id=id, name="Stock " + id, price=price, stock=stock, category=category))


def order(qty=1, op="submit", **other):
    return (op, dict(customer="D", lines={"X": qty, **other}))


SNAP = ("snapshot", {})
CANCEL = ("cancel", dict(id="$first"))


def cases():
    out = []

    def add(group, rule, *steps):
        out.append(
            dict(
                id=f"P{len(out) + 1:02}",
                group=group,
                rule=rule,
                visibility=RULES[rule][0],
                steps=[person(), item(), *steps, SNAP],
            )
        )

    for edit in [
        person("Silver"),
        person("Standard", "New Delta"),
        person("Platinum"),
        item(5512),
        item(-1),
        item(stock=0),
    ]:
        add("catalog", "tier" if edit[0] == "customer" else "adjust", edit)
    for flow in [
        [order()],
        [order(), CANCEL],
        [order(), CANCEL, CANCEL],
        [("cancel", dict(id="unknown"))],
        [order(0)],
        [order(-2)],
        [order(1, Y=1)],
        [order(), person("Standard"), order()],
    ]:
        add("lifecycle", "release" if CANCEL in flow else "reserve", *flow)
    for tier, price in [
        ("Gold", 99999),
        ("Gold", 100000),
        ("Gold", 100001),
        ("Silver", 99000),
        ("Silver", 154799),
        ("Standard", 100001),
        ("Standard", 77777),
        ("Gold", 161789),
    ]:
        add("discount", "bulk" if price >= 99999 else "tier", person(tier), item(price), order())
    for price in [1, 50, 199, 1505, 7333, 38775]:
        add("tax", "round" if price in (50, 1505, 7333) else "tax", item(price), order())
    for flow in [
        [order(4)],
        [order(3), order()],
        [order(2), CANCEL, order(3)],
        [order(2), item(stock=1)],
        [order(), item(stock=9)],
        [order(2, "quote")],
        [item(stock=1, id="Y"), order(2, Y=2)],
        [order(3), SNAP, CANCEL],
    ]:
        add(
            "inventory",
            "adjust" if len(flow) > 1 and flow[1][0] == "product" else "stock",
            item(stock=3),
            *flow,
        )
    add("exceptions", "studio", item(137657, category="Studio"), order())
    add("exceptions", "studio", item(76001, category="Studio", id="Y"), order(3, Y=1))
    add("exceptions", "limit", item(19), order(999))
    add("exceptions", "limit", item(19), order(1000))
    return out
