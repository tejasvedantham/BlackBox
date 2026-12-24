"""One foreground owner. Ctrl-C shuts down only the processes started here."""

import argparse
import contextlib
import os
import signal
import socket
import subprocess
import sys
import time

from blackbox.build import frozen
from blackbox.protocol import ROOT, WORK, doctor
from blackbox.sandbox import IMAGE


def stop(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=12)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


@contextlib.contextmanager
def launch(uid=None, database=None, extended=False):
    commands = {4300: ["uvicorn", "blackbox.workspace:create_app", "--factory", "--port", "4300"]}
    if database:
        commands.update(
            {
                4210: [
                    "http.server",
                    "4210",
                    "--directory",
                    "reference-app/ui/dist",
                    "--bind",
                    "127.0.0.1",
                ],
                8010: ["uvicorn", "meridian:create_app", "--factory", "--port", "8010"],
            }
        )
    if uid:
        frozen(WORK, uid)
        commands.update(
            {
                4400: [
                    "http.server",
                    "4400",
                    "--directory",
                    "reference-app/ui/dist",
                    "--bind",
                    "127.0.0.1",
                ],
                8400: ["uvicorn", "evaluation.bridge:create_app", "--factory", "--port", "8400"],
            }
        )
    for port in commands:
        with socket.socket() as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("127.0.0.1", port))
    with contextlib.ExitStack() as stack:
        procs = {}
        for port, cmd in commands.items():
            env = {k: os.environ[k] for k in ("PATH", "PYTHONPATH", "HOME") if k in os.environ}
            if port == 4300:
                env["BLACKBOX_ALLOW_LIVE"] = os.getenv("BLACKBOX_ALLOW_LIVE", "0")
                env["BLACKBOX_OFFLINE"] = os.getenv("BLACKBOX_OFFLINE", "0")
                env["BLACKBOX_CANDIDATE"] = uid or ""
            if (
                port == 4300
                and env["BLACKBOX_ALLOW_LIVE"] == "1"
                and "OPENAI_API_KEY" in os.environ
            ):
                env["OPENAI_API_KEY"] = os.environ["OPENAI_API_KEY"]
            if port == 8010:
                env["MERIDIAN_DB"] = str(database)
                env["MERIDIAN_EXTENDED"] = "1" if extended else "0"
            if port == 8400:
                env["BLACKBOX_EXPORT"] = uid
            proc = procs[port] = subprocess.Popen(
                [sys.executable, "-m", *cmd],
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            stack.callback(stop, proc)
        for port, proc in procs.items():
            for _ in range(150):
                if proc.poll() is not None:
                    raise RuntimeError(f"Startup failed on {port}")
                with socket.socket() as s:
                    if s.connect_ex(("127.0.0.1", port)) == 0:
                        break
                time.sleep(0.1)
            else:
                raise TimeoutError(port)
            print(f"http://127.0.0.1:{port}", flush=True)
        yield procs


def pilot():
    from infrastructure.rehearse import ASTRA, restore

    ids = restore(path=ROOT / "examples/astra-pilot.zip", expected=ASTRA)
    report = WORK / "private" / ("score-" + "-".join(ids) + ".json")
    if not report.exists():
        from evaluation.score import evaluate
        from evaluation.seal import seal

        print("Scoring the saved pilot in Docker. First launch may take a few minutes.", flush=True)
        seal(WORK / "private" / "pilot-v1.json", False)
        evaluate(ids)
    return ids[-1]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pilot", action="store_true")
    p.add_argument("--candidate")
    p.add_argument("--extended", action="store_true")
    p.add_argument(
        "--fresh",
        action="store_true",
        help="Create a fresh demo database without erasing previous runs",
    )
    args = p.parse_args()
    deps = doctor()
    required = ["node", "ffmpeg", "ffprobe"]
    if args.candidate or args.pilot:
        required.append("docker")
    missing = [name for name in required if deps[name] == "unavailable"]
    if missing:
        p.error(
            "Unavailable dependencies: "
            + ", ".join(missing)
            + ". Check ./bb doctor and ./bb setup."
        )
    if args.pilot or args.candidate or os.getenv("BLACKBOX_ALLOW_LIVE") == "1":
        if subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True).returncode:
            p.error("Start Docker and run ./bb setup to install the candidate runtime.")
    if args.pilot:
        args.candidate = pilot()
    if args.candidate:
        _, meta = frozen(WORK, args.candidate)
        if args.extended and not meta.get("extended"):
            p.error("The selected candidate uses the pilot protocol")
        args.extended = bool(meta.get("extended"))

    subprocess.run([str(ROOT / "bb"), "npm", "run", "build"], check=True)
    db = WORK / (
        "demo-" + str(time.time_ns()) + ".sqlite"
        if args.fresh
        else ("extended.sqlite" if args.extended else "demo.sqlite")
    )
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        with launch(args.candidate, db, args.extended) as procs:
            print("\nOpen BlackBox at http://127.0.0.1:4300", flush=True)
            if args.candidate:
                print(
                    "Original http://127.0.0.1:4210   Candidate http://127.0.0.1:4400", flush=True
                )
            else:
                print("Open API settings to check the key and model before running.", flush=True)
            while all(x.poll() is None for x in procs.values()):
                time.sleep(0.5)
            raise RuntimeError("A project process exited")
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
