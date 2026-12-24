"""Host-only experiment registry. Only BRIEF and CONTRACT are public inputs."""

import hashlib
import json
import shutil
import sqlite3
import subprocess
import time
import uuid
from importlib.metadata import version
from pathlib import Path

from pydantic import BaseModel, Field

from .credentials import key

ROOT = Path(__file__).resolve().parents[3]
WORK = ROOT / "reconstruction-workspace"
MODEL = "gpt-6.3-astra"
BRIEF = "Reconstruct a wholesale order service with customer tiers, inventory, discounts, taxes and order lifecycle from supplied observations. Label all assumptions."
CONTRACT = """Use integer cents for money. Input operations:
customer(id,name,tier), product(id,name,category,price,stock), snapshot(),
quote(customer,lines), submit(customer,lines), cancel(id).
IDs are strings. lines maps product IDs to integer quantities. Tiers Standard, Silver, Gold.
customer and product create/update and return the object. Product stock is on hand,
available is sellable. Quotes return subtotal,discount,tax,total. Orders add id,customer,
lines,status. snapshot returns customers,products,orders arrays sorted by ID.
Failures return error with a semantic category. No mutation on rejection."""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(path, data):
    temp = path.with_suffix(".partial")
    temp.write_text(json.dumps(data, indent=2, sort_keys=True))
    temp.replace(path)


class Limits(BaseModel):
    seconds: int = Field(default=1800, gt=0)
    calls: int = Field(default=20, gt=0)
    retries: int = Field(default=2, ge=0)
    cents: int = Field(default=0, ge=0)


def doctor():
    results = {
        "free_gib": shutil.disk_usage(ROOT).free // 2**30,
        "api_key": bool(key()),
    }
    for name, args in dict(
        python=["--version"],
        node=["-v"],
        ffmpeg=["-version"],
        ffprobe=["-version"],
        docker=["info", "--format", "{{.ServerVersion}}"],
    ).items():
        try:
            results[name] = (
                subprocess.check_output([name, *args], stderr=subprocess.DEVNULL, timeout=10)
                .decode()
                .splitlines()[0]
            )
        except (OSError, subprocess.SubprocessError):
            results[name] = "unavailable"
    return results


class Run:
    def __init__(self, arm, live=False, limits=None, root=WORK, attempt=1):
        if arm not in ("A", "B", "C"):
            raise ValueError("Unknown arm")
        self.limits = limits or Limits()
        if live and not key():
            raise ValueError("Missing OPENAI_API_KEY in runtime environment")
        if live and not self.limits.cents:
            raise ValueError("Live runs require a positive budget")
        self.id = uuid.uuid4().hex
        self.path = root / self.id
        self.path.mkdir(parents=True, mode=0o700)
        self.meta = dict(
            id=self.id,
            arm=arm,
            provider="live" if live else "fixture",
            model=MODEL,
            prompt_version="1",
            attempt=attempt,
            started=time.time(),
            limits=self.limits.model_dump(),
            calls=0,
            spent=0,
            reserved=0,
            inputs={"brief": digest((BRIEF + CONTRACT).encode())},
            versions={p: version(p) for p in ["openai", "fastapi", "pydantic"]},
            lock=digest((ROOT / "uv.lock").read_bytes()),
        )
        self.stage("created")

    def configure_experiment(self, *, sampled=False, extended=False):
        if sampled:
            if self.meta["provider"] != "live":
                raise ValueError("Sampled video requires a live provider")
            self.meta.update(sampled=True, prompt_version="2-sampled")
            self.stage("sampled")
        if extended:
            self.meta["extended"] = True
            self.meta["inputs"]["brief"] = digest((BRIEF + contract(self)).encode())
            self.stage("extended")

    def stage(self, state, detail=""):
        if state in {"awaiting-evidence", "credit-exhausted"}:
            self.meta.setdefault("waiting_since", time.time())
        elif "waiting_since" in self.meta:
            self.meta["idle_seconds"] = (
                self.meta.get("idle_seconds", 0) + time.time() - self.meta.pop("waiting_since")
            )
        self.meta.update(state=state, updated=time.time())
        save(self.path / "manifest.json", self.meta)
        with sqlite3.connect(self.path.parent / "registry.sqlite") as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY,run TEXT,t REAL,state TEXT,detail TEXT)"
            )
            db.execute(
                "INSERT INTO events(run,t,state,detail) VALUES(?,?,?,?)",
                (self.id, time.time(), state, detail),
            )

    def elapsed(self):
        until = self.meta.get("waiting_since", time.time())
        return until - self.meta["started"] - self.meta.get("idle_seconds", 0)

    def check(self):
        if (self.path / "cancel").exists():
            raise InterruptedError("Run cancelled")
        if self.elapsed() >= self.limits.seconds:
            raise TimeoutError("Time limit reached")

    def reserve(self, cents):
        self.check()
        m = self.meta
        if (
            cents <= 0
            or m["calls"] >= self.limits.calls
            or m["spent"] + m["reserved"] + cents > self.limits.cents
        ):
            raise ValueError("Call or budget limit reached")
        m["calls"] += 1
        m["reserved"] += cents
        self.stage("reserved")

    def settle(self, amount, reservation):
        if not 0 <= amount <= reservation <= self.meta["reserved"]:
            raise ValueError("Invalid settlement")
        self.meta["spent"] += amount
        self.meta["reserved"] -= reservation
        self.stage("settled")


EXTENSION = """
Extended scope: include actor ('sales', 'manager', 'finance', default sales) and owner
on orders, approve(id), reject(id), invoice(id), pay(id,amount), report(). Order
states can include Pending, Confirmed, Rejected, Cancelled and Invoiced.
Invoices have id, order, total, balance and status (Open, Partial, Paid).
Payments have id, invoice, amount. Include invoices and payments arrays in snapshots.
Report confirmed (sales value), pending (count), invoiced, paid and outstanding.
Unsupported roles use the permission error category. Follow observations for semantics.
"""


def contract(run):
    return CONTRACT + (EXTENSION if run.meta.get("extended") else "")
