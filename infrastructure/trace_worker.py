"""Run only inside the disposable sandbox. Collect structural data, never request values."""

import json
import re
import sqlite3
import sys
import threading
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.engine import Engine

source = Path("service.py")
source.write_text(json.loads(sys.stdin.readline())["service.py"])
filename = str(source.resolve())
steps = []
sql_op = re.compile(
    r'\b(FROM|JOIN|INSERT(?: OR \w+)? INTO|UPDATE|DELETE FROM)\s+["\x60\[]?([\w]+)',
    re.I,
)


def record(kind, name, line):
    row = {"kind": kind, "name": name[:100], "line": line}
    if len(steps) < 120 and (not steps or steps[-1] != row):
        steps.append(row)


def profile(frame, what, arg):
    if what == "call" and frame.f_code.co_filename == filename:
        name = frame.f_code.co_name
        if not name.startswith("<"):
            record("call", name, frame.f_lineno)


@event.listens_for(Engine, "before_cursor_execute")
def capture(conn, cursor, statement, parameters, context, many):
    frame = sys._getframe(1)
    while frame and frame.f_code.co_filename != filename:
        frame = frame.f_back
    for match in sql_op.finditer(statement):
        verb, table = match.groups()
        verb = verb.upper().split()[0]
        record(
            "read" if verb in {"FROM", "JOIN"} else verb.lower(),
            table,
            frame.f_lineno if frame else 0,
        )


def tables():
    for path in Path.cwd().iterdir():
        if not path.is_file() or path.is_symlink():
            continue
        with path.open("rb") as f:
            if f.read(16) != b"SQLite format 3\x00":
                continue
        db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        try:
            for row in db.execute(
                "SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ):
                name = row["name"]
                columns = db.execute(
                    'SELECT name,type,pk,"notnull" FROM pragma_table_info(?)', (name,)
                )
                references = db.execute(
                    'SELECT "from","table","to" FROM pragma_foreign_key_list(?)', (name,)
                )
                yield dict(
                    name=name, columns=list(map(dict, columns)), refs=list(map(dict, references))
                )
        finally:
            db.close()


def sample(client, extended):
    traces = []

    def request(op, **body):
        steps.clear()
        try:
            response = client.post("/action/" + op, json=body)
            reply = response.json()
            result = str(reply.get("error") or reply.get("status") or "OK")
            status = response.status_code
        except Exception:
            reply, status, result = {}, 0, "Exception"
        traces.append(dict(op=op, steps=steps.copy(), result=result[:80], status=status))
        return reply.get("id", "")

    request("customer", id="C1", name="Workshop", tier="Gold")
    request("product", id="P1", name="Desk", price=162000, stock=20, category="Desk")
    request("quote", customer="C1", lines={"P1": 1})
    order = request("submit", customer="C1", lines={"P1": 1})
    request("cancel", id=order)
    if extended:
        for action in ("reject", "approve"):
            order = request("submit", customer="C1", lines={"P1": 4})
            request(action, actor="manager", id=order)
        invoice = request("invoice", actor="finance", id=order)
        request("pay", actor="finance", id=invoice, amount=100)
        request("report", actor="finance")
    request("snapshot")
    return traces


from service import app  # noqa: E402

_, options = json.loads(sys.stdin.readline())
with TestClient(app) as client:
    threading.setprofile_all_threads(profile)
    try:
        traces = sample(client, options["extended"])
    finally:
        threading.setprofile_all_threads(None)
    routes = [
        {"path": route.path, "method": method, "name": route.name}
        for route in app.routes
        if getattr(route, "include_in_schema", False)
        for method in sorted(route.methods)
    ]
    print(json.dumps(dict(tables=list(tables()), routes=routes, traces=traces)), flush=True)
