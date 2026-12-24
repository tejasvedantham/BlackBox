"""Compare previously scored silent/narrated runs after checking identical visuals."""

import argparse
import json
import subprocess
from pathlib import Path

from blackbox.build import frozen
from blackbox.protocol import WORK

from infrastructure.narrate import video_digest


def has_audio(path):
    streams = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "a",
            "-show_entries",
            "stream=index",
            "-of",
            "csv=p=0",
            str(path),
        ]
    )
    return bool(streams.strip())


def compare(silent, narrated, root=WORK):
    reports = [json.loads(path.read_text()) for path in [silent, narrated]]
    if any(r["provider"] != "live" or r["denominator"] != 150 for r in reports):
        raise ValueError("Two extended live reports required")
    if reports[0]["arms"]["A"]["id"] != reports[1]["arms"]["A"]["id"]:
        raise ValueError("Use a shared brief-only control")
    result = {}
    for arm in ("B", "C"):
        first, second = [r["arms"][arm] for r in reports]
        uids = [v["id"] for v in (first, second)]
        meta = [frozen(root, uid)[1] for uid in uids]
        if any(meta[0][k] != meta[1][k] for k in ("model", "prompt_version", "limits", "lock")):
            raise ValueError("Settings differ")
        clips = [sorted((root / uid).glob("source-*")) for uid in uids]
        if not clips[0] or len(clips[0]) != len(clips[1]):
            raise ValueError("Unmatched source count")
        for i, (a, b) in enumerate(zip(*clips, strict=True)):
            if video_digest(a) != video_digest(b):
                raise ValueError("Visual streams differ")
            if i == 0 and (has_audio(a) or not has_audio(b)):
                raise ValueError("Expected silent then narrated input")
            if i > 0 and a.read_bytes() != b.read_bytes():
                raise ValueError("Follow-up clips differ")
        result[arm] = dict(
            silent=first["passed"],
            narrated=second["passed"],
            delta=second["passed"] - first["passed"],
            gains=sorted(first["first_divergences"].keys() - second["first_divergences"].keys()),
            losses=sorted(second["first_divergences"].keys() - first["first_divergences"].keys()),
        )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("silent", type=Path)
    p.add_argument("narrated", type=Path)
    a = p.parse_args()
    print(json.dumps(compare(a.silent, a.narrated), indent=2))
