"""Typed observations with immutable source coordinates."""

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .protocol import digest, save


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Event(Schema):
    start_ms: int = Field(ge=0)
    end_ms: int = Field(gt=0)
    screen: str = Field(min_length=1)
    action: str = Field(min_length=1)
    inputs: dict[str, str | int]
    before: dict[str, str | int]
    after: dict[str, str | int]
    unreadable: list[str]

    @model_validator(mode="after")
    def check(self):
        if self.start_ms >= self.end_ms:
            raise ValueError("Empty interval")
        for d in (self.inputs, self.before, self.after):
            for name, value in d.items():
                if name in ("total", "price", "discount", "tax", "subtotal") and (
                    type(value) is not int or value < 0
                ):
                    raise ValueError("Expected nonnegative integer cents")
        return self


class Events(Schema):
    events: list[Event]


class Screen(Schema):
    label: str
    fields: list[str]
    actions: list[str]
    start_ms: int
    end_ms: int


class Screens(Schema):
    screens: list[Screen]


def media(path):
    p = Path(path)
    if not p.is_file() or p.is_symlink() or p.suffix.lower() not in (".mp4", ".mov", ".webm"):
        raise ValueError("Select a local MP4, MOV or WebM")
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-protocol_whitelist",
                "file",
                "-select_streams",
                "v:0",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(p.resolve()),
            ],
            timeout=30,
        )
    )
    stream = info["streams"][0]
    with p.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    return dict(
        digest=sha,
        duration=round(float(info["format"]["duration"]) * 1000),
        width=stream["width"],
        height=stream["height"],
        time_base=stream["time_base"],
    )


def clip(path, start, end, out):
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-ss",
            str(start / 1000),
            "-i",
            str(path.resolve()),
            "-t",
            str((end - start) / 1000),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-c:a",
            "aac",
            str(out),
        ],
        check=True,
        timeout=180,
    )


def windows(duration):
    """One-second overlap preserves transitions near two-minute clip boundaries."""
    for start in range(0, duration, 119000):
        yield start, min(start + 120000, duration)
        if start + 120000 >= duration:
            break


def extract(run, path, ask):
    src = media(path)
    duration = src["duration"]
    key = src["digest"]
    run.meta["inputs"][key] = src
    run.stage("indexing")
    folder = run.path / key
    folder.mkdir(exist_ok=True)
    screens = ask(
        Screens,
        "Identify navigation and screen time ranges in milliseconds. Report only visible facts.",
        path,
    )
    screen_rows = []
    for i, s in enumerate(screens.screens):
        if not 0 <= s.start_ms < s.end_ms <= duration:
            raise ValueError("Invalid screen range")
        screen_rows.append(dict(id=f"S{i}", **s.model_dump()))
    save(folder / "screens.json", screen_rows)
    rows = []

    # Keep optional reinspections from exhausting the build budget on long videos.
    rechecks = 0

    def scan(start, end, focus=False):
        nonlocal rechecks
        run.check()
        with tempfile.TemporaryDirectory(dir=run.path) as tmp:
            part = path
            if start or end != duration:
                part = Path(tmp) / "part.mp4"
                clip(path, start, end, part)
            prompt = (
                ("Inspect closely at high frame rate. " if focus else "")
                + """List visible actions and changes in displayed state, including the initial screen.
Use the destination heading as screen. Use clip-relative millisecond intervals, at most
"""
                + str(end - start)
                + """ ms. Include each visible recalculation. Name actions by their result,
such as Inspect <screen>, Saved <name>, Quote <tier>, Order confirmed, Order cancelled,
or the exact rejection message. Use integer cents for subtotal, price, total, tax and discount.
Use tier, customer, category and quantity when visible. In after.visible transcribe relevant
displayed messages and state verbatim. For inventory include available-0, available-1, etc.
in displayed row order as integer counts. Omit unreadable values and name them in unreadable.
No hypotheses or explanations."""
            )
            if run.meta.get("silent_control") and start and not focus:
                from .matched import shared_events

                batch = shared_events(run, ask, part, start, end, prompt)
            else:
                batch = ask(Events, prompt, part)
            for e in batch.events:
                if e.end_ms > end - start:
                    raise ValueError("Evidence outside clip")
                if (
                    not focus
                    and rechecks < 2
                    and (e.unreadable or (e.end_ms - e.start_ms < 500 and "total" in e.after))
                ):
                    rechecks += 1
                    scan(
                        max(start, start + e.start_ms - 1500),
                        min(end, start + e.end_ms + 1500),
                        True,
                    )
                row = dict(**e.model_dump(), clip_id=f"{key[:12]}-{start}-{end}")
                row["start_ms"] += start
                row["end_ms"] += start
                duplicate = next(
                    (
                        r
                        for r in rows
                        if r["screen"] == e.screen
                        and r["action"] == e.action
                        and r["inputs"] == e.inputs
                        and r["start_ms"] < row["end_ms"]
                        and r["end_ms"] > row["start_ms"]
                    ),
                    None,
                )
                if duplicate:
                    if len(duplicate["unreadable"]) <= len(e.unreadable):
                        continue
                    rows.remove(duplicate)
                rows.append(row)

    for start, end in windows(duration):
        scan(start, end)
    return persist(folder, key, rows)


def persist(folder, key, rows):
    index = {}
    for r in sorted(rows, key=lambda x: x["start_ms"]):
        rid = digest((key + json.dumps(r, sort_keys=True)).encode())[:20]
        r["id"] = rid
        index[rid] = dict(source=key, start_ms=r["start_ms"], end_ms=r["end_ms"], event=rid)
    if not rows:
        raise ValueError("No observable events")
    (folder / "events.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in sorted(rows, key=lambda x: x["start_ms"]))
    )
    save(folder / "evidence-index.json", index)
    return rows


def paired(run, path, origin, followup=False):
    """Hold measurement noise fixed in a paired B/C study. Copy observations only."""
    import re

    if run.meta["arm"] != "C" or not re.fullmatch("[0-9a-f]{32}", origin):
        raise ValueError("Pairing requires arm C and a valid source run")
    source = run.path.parent / origin
    meta = json.loads((source / "manifest.json").read_text())
    info = media(path)
    key = info["digest"]
    if (
        meta["arm"] != ("C" if followup else "B")
        or meta["inputs"].get(key) != info
        or bool(meta.get("extended")) != bool(run.meta.get("extended"))
        or any(
            meta[k] != run.meta[k]
            for k in ("provider", "model", "prompt_version", "lock", "limits")
        )
    ):
        raise ValueError("Incompatible observation source")
    folder = run.path / key
    folder.mkdir(exist_ok=True)
    field = "followup_digest" if followup else "paired_digest"
    if followup and not any(media(f)["digest"] == key for f in source.glob("source-1.*")):
        raise ValueError("Expected identical first follow-up")
    location = folder if run.meta.get(field) else source / key
    data = (location / "events.jsonl").read_bytes()
    fingerprint = digest(data)
    if run.meta.get(field, fingerprint) != fingerprint:
        raise ValueError("Paired observations changed")
    rows = []
    for line in data.splitlines():
        row = json.loads(line)
        rid = row.pop("id")
        clip_id = row.pop("clip_id")
        event = Event.model_validate(row)
        if event.end_ms > info["duration"] or not clip_id.startswith(key[:12] + "-"):
            raise ValueError("Wrong source coordinates")
        row["clip_id"] = clip_id
        if digest((key + json.dumps(row, sort_keys=True)).encode())[:20] != rid:
            raise ValueError("Paired observation changed")
        rows.append(row)
    screens = json.loads((location / "screens.json").read_text())
    save(folder / "screens.json", screens)
    run.meta["inputs"][key] = info
    result = persist(folder, key, rows)
    run.meta[field] = fingerprint
    run.stage("paired-observations", origin)
    return result
