"""Meridian reference service. Never mount this directory in the candidate container."""

import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

DEFAULT = Path(__file__).resolve().parents[1] / "reconstruction-workspace" / "meridian.sqlite"


class Rejected(Exception):
    pass


def require(condition, category):
    if not condition:
        raise Rejected(category)


def percent(cents, points):
    return (cents * points + 5000) // 10000


def quote(state, customer, lines):
    require(customer in state["customers"], "missing")
    require(isinstance(lines, dict) and lines, "invalid")
    subtotal = eligible = 0
    for sku, qty in lines.items():
        require(type(qty) is int and 0 < qty <= 999, "invalid")
        p = state["products"].get(sku)
        require(p, "missing")
        require(p["available"] >= qty, "stock")
        subtotal += p["price"] * qty
        if p["category"] != "Studio":
            eligible += p["price"] * qty
    tier = state["customers"][customer]["tier"]
    rate = {"Gold": 1000, "Silver": 500, "Standard": 0}[tier]
    discount = percent(subtotal, rate)
    if subtotal > 100000:
        discount += percent(eligible - percent(eligible, rate), 300)
    tax = percent(subtotal - discount, 825)
    return dict(subtotal=subtotal, discount=discount, tax=tax, total=subtotal - discount + tax)


def apply(s, op, d):
    if op == "snapshot":
        return {k: sorted(v.values(), key=lambda x: x["id"]) for k, v in s.items()}
    if op in ("customer", "product"):
        key = d["id"]
        require(
            isinstance(key, str) and key and isinstance(d["name"], str) and d["name"].strip(),
            "invalid",
        )
        if op == "customer":
            require(d["tier"] in ("Gold", "Silver", "Standard"), "invalid")
            record = {k: d[k] for k in ["id", "name", "tier"]}
        else:
            require(
                all(type(d[k]) is int and 0 <= d[k] <= 100000000 for k in ("price", "stock"))
                and isinstance(d["category"], str),
                "invalid",
            )
            old = s["products"].get(key, {"stock": 0, "available": 0})
            available = d["stock"] - old["stock"] + old["available"]
            require(available >= 0, "stock")
            record = {k: d[k] for k in ["id", "name", "category", "price", "stock"]}
            record["available"] = available
        s[op + "s"][key] = record
        return record
    if op in ("submit", "quote"):
        c, lines = d["customer"], d["lines"]
        totals = quote(s, c, lines)
        if op == "quote":
            return totals
        key = f"SO-{len(s['orders']) + 1001}"
        for sku, qty in lines.items():
            s["products"][sku]["available"] -= qty
        order = dict(id=key, customer=c, lines=lines, status="Confirmed", **totals)
        s["orders"][key] = order
        return order
    if op == "cancel":
        order = s["orders"].get(d["id"])
        require(order, "missing")
        require(order["status"] == "Confirmed", "state")
        for sku, qty in order["lines"].items():
            s["products"][sku]["available"] += qty
        order["status"] = "Cancelled"
        return order
    raise Rejected("unsupported")


class Store:
    def __init__(self, path, extended=False):
        self.extended = extended
        self.path = Path(path)
        self.path.parent.mkdir(exist_ok=True, parents=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS ledger(id INTEGER PRIMARY KEY, state TEXT NOT NULL)"
            )
            db.execute(
                "INSERT OR IGNORE INTO ledger VALUES(1,?)",
                (json.dumps(dict(customers={}, products={}, orders={})),),
            )

    def call(self, op, **data):
        try:
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                s = json.loads(db.execute("SELECT state FROM ledger WHERE id=1").fetchone()[0])
                if self.extended:
                    from extended import execute

                    result = execute(s, op, data)
                else:
                    result = apply(s, op, data)
                if op not in ("snapshot", "quote"):
                    db.execute("UPDATE ledger SET state=? WHERE id=1", (json.dumps(s),))
                return result
        except Rejected as error:
            return {"error": str(error)}
        except (KeyError, TypeError, ValueError):
            return {"error": "invalid"}


def create_app():
    app = FastAPI(title="Meridian")
    store = Store(os.getenv("MERIDIAN_DB", DEFAULT), os.getenv("MERIDIAN_EXTENDED") == "1")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:4210", "http://127.0.0.1:4200", "http://localhost:4200"],
        allow_methods=["POST"],
        allow_headers=["Content-Type"],
    )

    @app.post("/action/{operation}")
    def action(operation: str, data: dict):
        return store.call(operation, **data)

    return app
