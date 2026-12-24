"""Offline plumbing fixture only. It deliberately has incomplete pricing."""

import os

from alembic.migration import MigrationContext
from alembic.operations import Operations
from fastapi import FastAPI
from pydantic import RootModel
from sqlalchemy import JSON, Column, String, create_engine, inspect, select
from sqlalchemy.orm import DeclarativeBase, Session


class Base(DeclarativeBase):
    pass


class Record(Base):
    __tablename__ = "records"
    kind = Column(String, primary_key=True)
    id = Column(String, primary_key=True)
    value = Column(JSON, nullable=False)


class Request(RootModel[dict]):
    pass


db = create_engine("sqlite:///" + os.environ.get("DB_NAME", "candidate.db"))


def migrate():
    with db.begin() as conn:
        if not inspect(conn).has_table("records"):
            Operations(MigrationContext.configure(conn)).create_table(
                "records",
                Column("kind", String, primary_key=True),
                Column("id", String, primary_key=True),
                Column("value", JSON, nullable=False),
            )


migrate()
app = FastAPI()


@app.post("/action/{op}")
def dispatch(op: str, body: Request):
    d = body.root
    with Session(db) as s, s.begin():

        def get(kind, key):
            r = s.get(Record, (kind, key))
            return r.value if r else None

        def put(kind, row):
            s.merge(Record(kind=kind, id=row["id"], value=row))
            return row

        def all_of(kind):
            return list(
                s.scalars(select(Record.value).where(Record.kind == kind).order_by(Record.id))
            )

        if op == "snapshot":
            return {k + "s": all_of(k) for k in ("order", "customer", "product")}
        if op == "customer":
            if d["tier"] not in ("Gold", "Silver", "Standard"):
                return {"error": "invalid"}
            return put(op, d)
        if op == "product":
            if min(d["stock"], d["price"]) < 0:
                return {"error": "invalid"}
            return put(op, dict(**d, available=d["stock"]))
        if op == "cancel":
            order = get("order", d["id"])
            if not order:
                return {"error": "missing"}
            if order["status"] != "Confirmed":
                return {"error": "state"}
            for key, n in order["lines"].items():
                p = get("product", key)
                put("product", {**p, "available": p["available"] + n})
            return put("order", {**order, "status": "Cancelled"})
        if op not in ("quote", "submit"):
            return {"error": "unsupported"}
        customer = get("customer", d["customer"])
        if not customer:
            return {"error": "missing"}
        subtotal = 0
        for key, n in d["lines"].items():
            p = get("product", key)
            if not p:
                return {"error": "missing"}
            if n <= 0:
                return {"error": "invalid"}
            if p["available"] < n:
                return {"error": "stock"}
            subtotal += p["price"] * n
        discount = 0
        tax = 0
        result = dict(
            subtotal=subtotal, discount=discount, tax=tax, total=subtotal - discount + tax
        )
        if op == "quote":
            return result
        for key, n in d["lines"].items():
            p = get("product", key)
            put("product", {**p, "available": p["available"] - n})
        return put(
            "order", dict(id=str(len(all_of("order")) + 1), **d, status="Confirmed", **result)
        )
