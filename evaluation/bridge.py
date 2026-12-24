"""Pure transport bridge for an isolated, frozen service."""

import os
import threading
import time
from contextlib import asynccontextmanager

from blackbox.build import frozen
from blackbox.protocol import WORK
from blackbox.sandbox import Sandbox
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware


def create_app():
    files, _ = frozen(WORK, os.environ["BLACKBOX_EXPORT"])
    worker = Sandbox(files)
    lock = threading.Lock()

    @asynccontextmanager
    async def lifecycle(app):
        try:
            yield
        finally:
            worker.close()

    app = FastAPI(lifespan=lifecycle)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:4400", "http://localhost:4400"],
        allow_methods=["POST"],
        allow_headers=["Content-Type"],
    )

    @app.post("/action/{op}")
    def dispatch(op: str, d: dict):
        if not op.isalpha():
            raise HTTPException(404)
        with lock:
            worker.deadline = time.monotonic() + 10
            try:
                return worker.call(op, **d)
            except (TimeoutError, RuntimeError, ValueError, BrokenPipeError):
                worker.close()
                raise HTTPException(502, "Candidate worker stopped") from None

    return app
