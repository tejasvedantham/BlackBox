"""Transmit plain file contents only. Never import or mount candidate code on the host."""

import json
import os
import selectors
import subprocess
import time
import uuid

from .protocol import ROOT

IMAGE = "blackbox-runtime:1"
NAMES = {"service.py", "test_service.py"}


def validate(files):
    if set(files) != NAMES or any(
        not isinstance(text, str) or not text.strip() or len(text) > 200000
        for text in files.values()
    ):
        raise ValueError("Expected exactly two bounded source files")


class Sandbox:
    def __init__(self, files, mode="serve", seconds=45):
        validate(files)
        self.name = "bb-" + uuid.uuid4().hex
        self.deadline = time.monotonic() + seconds
        self.buf = b""
        script = "trace_worker.py" if mode == "trace" else "worker.py"
        self.proc = subprocess.Popen(
            [
                "docker",
                "run",
                "--rm",
                "--pull=never",
                "--name",
                self.name,
                "-i",
                "--network=none",
                "--cap-drop=ALL",
                "--security-opt=no-new-privileges",
                "--memory=384m",
                "--cpus=1",
                "--pids-limit=48",
                "--read-only",
                "--user=10001:10001",
                "--tmpfs=/work:rw,noexec,nosuid,size=64m,uid=10001,gid=10001",
                "--tmpfs=/tmp:rw,noexec,nosuid,size=32m",
                "--log-driver=none",
                IMAGE,
                "python",
                "-Wignore",
                "-u",
                "-c",
                (ROOT / "infrastructure" / script).read_text(),
                mode,
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        try:
            self.send(files)
        except Exception:
            self.close()
            raise

    def send(self, data):
        self.proc.stdin.write((json.dumps(data) + "\n").encode())
        self.proc.stdin.flush()

    def line(self):
        with selectors.DefaultSelector() as selector:
            selector.register(self.proc.stdout, selectors.EVENT_READ)
            while b"\n" not in self.buf:
                left = self.deadline - time.monotonic()
                if left <= 0 or not selector.select(left):
                    raise TimeoutError("Sandbox deadline")
                part = os.read(self.proc.stdout.fileno(), 65536)
                if not part:
                    raise RuntimeError("Worker exited")
                self.buf += part
                if len(self.buf) > 1000000:
                    raise ValueError("Worker output too large")
            result, self.buf = self.buf.split(b"\n", 1)
            return result.decode(errors="replace")

    def tests(self):
        lines = []
        while len(lines) < 120:
            try:
                line = self.line()
            except RuntimeError:
                break
            if line == "TESTS_OK":
                return
            lines.append(line[:500])
        raise RuntimeError("\n".join(lines)[-4000:] or "Missing test result")

    def call(self, op, **data):
        self.send([op, data])
        line = self.line()
        try:
            reply = json.loads(line)
        except ValueError:
            raise RuntimeError("Invalid response: " + line[:300]) from None
        if not isinstance(reply, dict):
            raise ValueError("Expected object")
        return reply

    def close(self):
        try:
            self.proc.stdin.close()
        except BrokenPipeError:
            pass
        try:
            self.proc.wait(timeout=1)
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "rm", "-f", self.name], capture_output=True, timeout=10)
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
