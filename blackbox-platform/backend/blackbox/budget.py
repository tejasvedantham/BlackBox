"""Optional shared cap across multiple run IDs. Retain uncertain debits on interruption."""

import sqlite3
from contextlib import closing
from uuid import uuid4


APPLICATION_LIMIT_CENTS = 2000


class Ledger:
    def __init__(self, root, name, limit):
        self.path = root / "registry.sqlite"
        self.name = name
        self.limit = limit

    def hold(self, cents):
        token = uuid4().hex
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "CREATE TABLE IF NOT EXISTS holds(batch TEXT,token TEXT PRIMARY KEY,amount INTEGER,cap INTEGER)"
            )
            total = db.execute("SELECT COALESCE(SUM(amount),0) FROM holds").fetchone()[0]
            if cents <= 0 or total + cents > APPLICATION_LIMIT_CENTS:
                raise ValueError("Application-wide testing budget exhausted")
            spent, cap = db.execute(
                "SELECT COALESCE(SUM(amount),0),MIN(cap) FROM holds WHERE batch=?", (self.name,)
            ).fetchone()
            if cap is not None and cap != self.limit:
                raise ValueError("Experiment budget changed")
            if spent + cents > self.limit:
                raise ValueError("Experiment cap reached")
            db.execute("INSERT INTO holds VALUES(?,?,?,?)", (self.name, token, cents, self.limit))
        return token

    def charge(self, token, amount):
        if amount < 0:
            raise ValueError("Invalid charge")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "UPDATE holds SET amount=? WHERE batch=? AND token=?", (amount, self.name, token)
            )
