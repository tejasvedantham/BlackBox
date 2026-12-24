"""Bound visual input size before inference. Preserve audio and clip coordinates."""

import base64
import math
import subprocess
import tempfile
from pathlib import Path


def sample(path, duration):
    if not 0 < duration <= 1200000:
        raise ValueError("Sampled clips must be at most 20 minutes")
    step = max(
        500 if duration < 20000 else 2000 if duration < 60000 else 5000, math.ceil(duration / 64)
    )
    source = ["ffmpeg", "-v", "error", "-protocol_whitelist", "file", "-i", str(path.resolve())]
    parts = [
        dict(
            type="input_text",
            text=f"Sampled frames. Clip ends at {duration} ms. Stay within this interval. Report only the first observation of each change.",
        )
    ]
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        folder = Path(tmp)
        subprocess.run(
            source
            + [
                "-vf",
                f"fps=1000/{step}:round=up,scale=1280:800:force_original_aspect_ratio=decrease",
                "-frames:v",
                "64",
                "-q:v",
                "2",
                str(folder / "%03d.jpg"),
            ],
            check=True,
            timeout=120,
        )
        frames = sorted(folder.glob("*.jpg"))
        if not frames:
            raise ValueError("No video frames")
        for i, frame in enumerate(frames):
            parts.append(dict(type="input_text", text=f"{i * step} ms"))
            parts.append(
                dict(
                    type="input_image",
                    detail="high",
                    image_url="data:image/jpeg;base64,"
                    + base64.b64encode(frame.read_bytes()).decode(),
                )
            )
        audio = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-protocol_whitelist",
                "file",
                "-select_streams",
                "a:0",
                "-show_entries",
                "stream=index",
                "-of",
                "csv=p=0",
                str(path.resolve()),
            ],
            timeout=30,
        )
        if audio.strip():
            track = folder / "track.m4a"
            subprocess.run(
                source
                + [
                    "-map",
                    "0:a:0",
                    "-t",
                    str(duration / 1000),
                    "-ac",
                    "1",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "64k",
                    str(track),
                ],
                check=True,
                timeout=120,
            )
            parts.append(
                dict(
                    type="input_audio",
                    audio_url="data:audio/mp4;base64,"
                    + base64.b64encode(track.read_bytes()).decode(),
                )
            )
    # <=1000 patches/frame before multiplier, plus framing, timestamps and audio.
    return parts, len(frames) * 2500 + (math.ceil(duration / 1000) * 30 if audio.strip() else 0)
