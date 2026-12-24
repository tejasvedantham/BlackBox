"""Loopback-only review API. Private evaluator material stays outside artifact routes."""

import asyncio
import json
import os
import shutil
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from .budget import summary
from .build import frozen
from .credentials import key
from .diagrams import inspect_backend
from .evidence import media
from .pipeline import pipeline, resume
from .protocol import MODEL, ROOT, WORK, Limits, Run

pool = ThreadPoolExecutor(1)
lock = threading.Lock()
active = set()


def directory(uid):
    if len(uid) != 32 or any(c not in "0123456789abcdef" for c in uid):
        raise HTTPException(404)
    folder = WORK / uid
    if folder.is_symlink() or not (folder / "manifest.json").is_file():
        raise HTTPException(404)
    return folder


def read(file, default=None):
    return json.loads(file.read_text()) if file.exists() else default


def add_recording(run, upload):
    if not upload:
        return
    ext = Path(upload.filename or "").suffix.lower()
    if ext not in (".mp4", ".webm", ".mov"):
        raise HTTPException(422, "Unsupported recording")
    paths = sorted(run.path.glob("source-*"))
    if len(paths) >= 4:
        raise HTTPException(422, "Follow-up limit reached")
    target = run.path / f"source-{len(paths)}{ext}"
    try:
        with target.open("xb") as out:
            while chunk := upload.file.read(1024 * 1024):
                if out.tell() + len(chunk) > 500 * 1024**2:
                    raise ValueError("File exceeds limit")
                out.write(chunk)
        media(target)
    except Exception:
        target.unlink(missing_ok=True)
        raise HTTPException(422, "Invalid or oversized recording") from None


def schedule(run, finish=False):
    active.add(run.id)

    def execute():
        try:
            pipeline(run, sorted(run.path.glob("source-*")), finish=finish)
        except Exception:
            pass  # pipeline persists terminal state, never log sensitive request bodies
        finally:
            with lock:
                active.discard(run.id)

    pool.submit(execute)
    return {"id": run.id}


def create_app():
    app = FastAPI(title="BlackBox")
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    )

    @app.middleware("http")
    async def local(request: Request, call_next):
        if request.method != "GET" and request.headers.get("X-BlackBox") != "local":
            return JSONResponse({"detail": "Local client required"}, 403)
        # Allow a link to the static dashboard, never cross-site API or frame access.
        landing = (
            request.method == "GET"
            and request.url.path == "/"
            and request.headers.get("sec-fetch-mode") == "navigate"
            and request.headers.get("sec-fetch-dest") == "document"
        )
        if request.headers.get("sec-fetch-site") == "cross-site" and not landing:
            return JSONResponse({}, 403)
        return await call_next(request)

    @app.get("/api/config")
    def config():
        enabled = os.getenv("BLACKBOX_ALLOW_LIVE") == "1" and os.getenv("BLACKBOX_OFFLINE") != "1"
        return {
            "live": enabled,
            "key_present": bool(key()) if enabled else None,
            "model": MODEL,
            "candidate": os.getenv("BLACKBOX_CANDIDATE", ""),
            "budget": summary(WORK),
        }

    @app.post("/api/config/check")
    def check_model():
        from openai import (
            APIError,
            AuthenticationError,
            NotFoundError,
            OpenAI,
            PermissionDeniedError,
        )

        if not config()["live"]:
            raise HTTPException(403, "Start ./bb live to check access.")
        credential = key()
        if not credential:
            raise HTTPException(422, "Add OPENAI_API_KEY to .env.local.")
        try:
            with OpenAI(
                api_key=credential, base_url="https://api.openai.com/v1", timeout=10, max_retries=0
            ) as client:
                client.models.retrieve(MODEL)
            return {"status": "Available to this key"}
        except AuthenticationError:
            return {"status": "Key rejected. Check your credentials."}
        except (NotFoundError, PermissionDeniedError):
            return {"status": "Model unavailable or access denied"}
        except (APIError, ValueError):
            return {"status": "Could not verify access. Try again later."}

    @app.get("/api/runs")
    def runs():
        return sorted([read(p) for p in WORK.glob("*/manifest.json")], key=lambda m: -m["started"])

    @app.post("/api/runs")
    def new(
        arm: Literal["A", "B", "C"] = Form(),
        live: bool = Form(False),
        local: bool = Form(False),
        title: str = Form("", max_length=64),
        budget: int = Form(0),
        sampled: bool = Form(False),
        extended: bool = Form(False),
        sample: bool = Form(False),
        approved: bool = Form(False),
        video: UploadFile | None = None,
    ):
        if (extended or sampled) and not live:
            raise HTTPException(422, "Select Astra to configure this study")
        if live and (not approved or budget <= 0):
            raise HTTPException(422, "Approve remote processing and enter a budget")
        if sample and (video or extended or not (live or local) or arm == "A"):
            raise HTTPException(422, "Choose the pilot sample or a custom walkthrough")
        if (live and local) or bool(video or sample) != ((live or local) and arm != "A"):
            raise HTTPException(422, "Select a single provider and supply video for B or C")
        try:
            if live and os.getenv("BLACKBOX_ALLOW_LIVE") != "1":
                raise HTTPException(403, "Offline workspace")
            run = Run(arm, live, Limits(cents=budget))
            run.configure_experiment(sampled=sampled, extended=extended)
            run.meta["title"] = title.strip()
            run.stage("configured")
            if local:
                run.meta.update(provider="local", model="Vision + arithmetic grid")
                run.stage("offline")
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        try:
            if sample:
                with (ROOT / "examples/samples/pilot.mp4").open("rb") as clip:
                    add_recording(run, UploadFile(clip, filename="pilot.mp4"))
            else:
                add_recording(run, video)
        except HTTPException:
            run.stage("failed", "Recording invalid")
            raise
        with lock:
            return schedule(run)

    @app.post("/api/runs/{uid}/resume")
    def restart(
        uid: str,
        approved: bool = Form(False),
        video: UploadFile | None = None,
        finish: bool = Form(False),
    ):
        with lock:
            folder = directory(uid)
            meta = read(folder / "manifest.json")
            if uid in active or meta["state"] == "frozen":
                raise HTTPException(409, "Not resumable")
            if meta["provider"] == "live" and not approved:
                raise HTTPException(422, "Confirm remote processing")
            if video and (meta["arm"] != "C" or meta["state"] != "awaiting-evidence"):
                raise HTTPException(422, "No open question")
            if meta["provider"] == "live" and os.getenv("BLACKBOX_ALLOW_LIVE") != "1":
                raise HTTPException(403, "Offline workspace")
            if meta["state"] == "awaiting-evidence" and not video and not finish:
                raise HTTPException(422, "Add a clip or finish with current evidence")
            run = resume(uid, WORK)
            add_recording(run, video)
            return schedule(run, finish)

    @app.post("/api/runs/{uid}/cancel")
    def cancel(uid: str):
        with lock:
            folder = directory(uid)
            if uid not in active:
                raise HTTPException(409, "No active worker")
            (folder / "cancel").touch()
            return {"state": "cancelling"}

    @app.delete("/api/runs/{uid}")
    def delete(uid: str):
        with lock:
            path = directory(uid)
            if uid in active:
                raise HTTPException(409, "Stop the run first")
            if read(path / "manifest.json").get("remote_file"):
                raise HTTPException(409, "Remote file cleanup outstanding")
            shutil.rmtree(path)
            (WORK / "private" / "exports" / (uid + ".zip")).unlink(missing_ok=True)
            with sqlite3.connect(WORK / "registry.sqlite") as db:
                db.execute("DELETE FROM events WHERE run=?", (uid,))
            return {"removed": uid}

    @app.get("/api/runs/{uid}/events")
    async def events(uid: str, request: Request, after: int = 0):
        folder = directory(uid)

        async def stream():
            seq = max(after, int(request.headers.get("last-event-id", 0)))
            while folder.exists() and not await request.is_disconnected():
                db = sqlite3.connect(WORK / "registry.sqlite")
                try:
                    rows = db.execute(
                        "SELECT seq,state,detail FROM events WHERE run=? AND seq>? ORDER BY seq",
                        (uid, seq),
                    ).fetchall()
                finally:
                    db.close()
                for seq, state, detail in rows:
                    yield f"id: {seq}\ndata: {json.dumps([state, detail])}\n\n"
                if uid not in active:
                    yield "event: settled\ndata: done\n\n"
                    return
                await asyncio.sleep(0.5)

        return StreamingResponse(stream(), media_type="text/event-stream")

    @app.get("/api/runs/{uid}")
    def detail(uid: str):
        folder = directory(uid)
        meta = read(folder / "manifest.json")
        sources = sorted(folder.glob("source-*"))
        rows = read(folder / "fixture-events.json", [])
        for i, source in enumerate(sources):
            import hashlib

            with source.open("rb") as f:
                key = hashlib.file_digest(f, "sha256").hexdigest()
            file = folder / key / "events.jsonl"
            if file.exists():
                rows.extend(
                    {**json.loads(line), "source": i} for line in file.read_text().splitlines()
                )
        files = {}
        if meta["state"] == "frozen":
            files, _ = frozen(WORK, uid)
        revision = meta.get("revision", 0)
        scores = []
        for path in (WORK / "private").glob(f"score-*{uid}*.json"):
            report = read(path)
            scores.append(
                dict(
                    **report["arms"][meta["arm"]],
                    total=report["denominator"],
                    arms={k: v["passed"] for k, v in report["arms"].items()},
                )
            )
        return dict(
            meta=meta,
            active=uid in active,
            events=rows,
            sources=len(sources),
            spec=read(folder / f"spec-{revision}.json", {}),
            changes=read(folder / f"diff-{revision}.json", {}),
            files=files,
            scores=scores,
        )

    @app.post("/api/runs/{uid}/diagrams")
    def diagrams(uid: str):
        directory(uid)
        try:
            files, meta = frozen(WORK, uid)
        except (OSError, ValueError, KeyError):
            raise HTTPException(409, "A verified frozen export is required") from None
        try:
            return inspect_backend(files, meta)
        except (OSError, RuntimeError, ValueError, TimeoutError):
            raise HTTPException(
                503, "Inspection failed. Check Docker and the local runtime."
            ) from None

    @app.get("/api/runs/{uid}/video/{index}")
    def video(uid: str, index: int):
        sources = sorted(directory(uid).glob("source-*"))
        if not 0 <= index < len(sources):
            raise HTTPException(404)
        return FileResponse(sources[index])

    @app.get("/api/runs/{uid}/export")
    def export(uid: str):
        directory(uid)
        frozen(WORK, uid)
        return FileResponse(
            WORK / "private" / "exports" / (uid + ".zip"), filename="blackbox-" + uid + ".zip"
        )

    app.mount(
        "/",
        StaticFiles(directory=ROOT / "blackbox-platform/frontend/dist", html=True, check_dir=False),
    )
    return app
