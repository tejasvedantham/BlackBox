"""Validate bounded, structural observations from an isolated frozen service."""

import threading
from collections import OrderedDict
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .sandbox import Sandbox

Name = Annotated[str, StringConstraints(max_length=160)]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Column(Record):
    name: Name
    type: Name
    pk: int
    notnull: int


class Reference(Record):
    source: Name = Field(alias="from")
    table: Name
    to: Name | None


class Table(Record):
    name: Name
    columns: list[Column] = Field(max_length=128)
    refs: list[Reference] = Field(max_length=128)


class Route(Record):
    method: Name
    path: Name
    name: Name


class Step(Record):
    kind: Literal["call", "read", "insert", "update", "delete"]
    name: Name
    line: int = Field(ge=0, le=200000)


class Trace(Record):
    op: Name
    result: Name
    status: int
    steps: list[Step] = Field(max_length=120)


class Diagram(Record):
    routes: list[Route] = Field(max_length=64)
    tables: list[Table] = Field(max_length=48)
    traces: list[Trace] = Field(max_length=20)


_cache = OrderedDict()
_lock = threading.Lock()


def inspect_backend(files, meta):
    extended = bool(meta.get("extended"))
    key = (meta["output_digest"], extended)
    with _lock:
        if key not in _cache:
            with Sandbox(files, mode="trace", seconds=25) as worker:
                diagram = Diagram.model_validate(worker.call("trace", extended=extended))
            _cache[key] = diagram.model_dump(by_alias=True)
            if len(_cache) > 12:
                _cache.popitem(last=False)
        _cache.move_to_end(key)
        return _cache[key]
