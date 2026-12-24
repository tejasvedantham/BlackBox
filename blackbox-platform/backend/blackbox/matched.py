"""Paired narration experiment. Only share identical silent event inputs."""

import json
import re
import subprocess

from .evidence import Events, clip, media
from .protocol import digest, save
from .sampling import sample


def shared_events(run, ask, part, start, end, prompt):
    origin = run.meta["silent_control"]
    if not re.fullmatch("[a-f0-9]{32}", origin):
        raise ValueError("Invalid control")
    source = run.path.parent / origin
    meta = json.loads((source / "manifest.json").read_text())
    if (
        meta.get("silent_control")
        or meta["arm"] != "B"
        or any(
            meta[k] != run.meta[k]
            for k in ("provider", "model", "limits", "extended", "lock", "prompt_version")
        )
    ):
        raise ValueError("Wrong silent control")
    (video,) = source.glob("source-0.*")
    base = media(video)
    if base != meta["inputs"].get(base["digest"]):
        raise ValueError("Silent control changed")
    # Decode the entire audio track of this clip. A single nonzero sample
    # requires fresh analysis. Never reuse inference or generation results.
    pcm = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-i",
            str(part.resolve()),
            "-map",
            "0:a:0",
            "-f",
            "f32le",
            "pipe:1",
        ],
        timeout=60,
    )
    if not pcm or any(memoryview(pcm).cast("f")):
        return ask(Events, prompt, part)
    control = part.parent / "control.mp4"
    clip(video, start, end, control)
    duration = media(part)["duration"]
    if duration != media(control)["duration"]:
        raise ValueError("Control timing differs")
    visual, _ = sample(control, duration)
    actual, _ = sample(part, duration)
    if visual != [p for p in actual if p["type"] != "input_audio"]:
        raise ValueError("Control images or timestamps differ")
    key = ask.event_key(prompt, media(control)["digest"])
    payload = (source / (key + ".json")).read_bytes()
    batch = Events.model_validate_json(payload)
    checks = run.meta.setdefault("matched_clips", {})
    record = dict(cache=key, digest=digest(payload), source=media(part)["digest"])
    label = f"{start}-{end}"
    if checks.get(label, record) != record:
        raise ValueError("Control observations changed")
    checks[label] = record
    save(run.path / (ask.event_key(prompt, record["source"]) + ".json"), batch.model_dump())
    run.stage("matched-silent-clip", label)
    return batch
