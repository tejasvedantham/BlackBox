"""Mux an operator-supplied local audio track while preserving every video frame."""

import argparse
import hashlib
import subprocess
from pathlib import Path


def video_digest(path):
    p = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-map",
            "0:v:0",
            "-c",
            "copy",
            "-f",
            "h264",
            "pipe:1",
        ],
        capture_output=True,
        check=True,
    )
    return hashlib.sha256(p.stdout).digest()


def narrate(source, audio, output):
    if output.exists():
        raise FileExistsError(output)
    if not audio.is_file() or not source.is_file():
        raise ValueError("Local files required")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-n",
            "-i",
            str(source),
            "-i",
            str(audio),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-af",
            "apad",
            "-shortest",
            str(output),
        ],
        check=True,
    )
    if video_digest(source) != video_digest(output):
        raise RuntimeError("Visual stream changed")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for field in ["source", "audio", "output"]:
        p.add_argument(field, type=Path)
    args = p.parse_args()
    narrate(args.source, args.audio, args.output)
