"""Compare previously scored silent/narrated runs after checking identical visuals."""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from blackbox.build import frozen
from blackbox.evidence import clip, media, windows
from blackbox.protocol import WORK, digest
from blackbox.sampling import sample

from evaluation.score import verify_pair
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


def preflight(silent, narrated):
    """Compare the actual sampled inputs before spending any inference credit."""
    duration = media(silent)["duration"]
    if duration != media(narrated)["duration"] or video_digest(silent) != video_digest(narrated):
        raise ValueError("Visual streams differ")
    if has_audio(silent) or not has_audio(narrated):
        raise ValueError("Expected silent then narrated input")
    checks = []
    for start, end in [(0, duration), *windows(duration)]:
        with tempfile.TemporaryDirectory(dir=silent.parent) as folder:
            visual = []
            for index, path in enumerate([silent, narrated]):
                if start or end != duration:
                    part = Path(folder) / f"clip-{index}.mp4"
                    clip(path, start, end, part)
                    path = part
                parts, _ = sample(path, media(path)["duration"])
                sound = [p for p in parts if p["type"] == "input_audio"]
                if len(sound) != index or any(not p["audio_url"].split(",", 1)[1] for p in sound):
                    raise ValueError("Missing or unexpected sampled audio")
                visual.append([p for p in parts if p["type"] != "input_audio"])
            if visual[0] != visual[1]:
                raise ValueError(f"Different frames or timestamps in {start}..{end} ms")
            checks.append(
                dict(
                    start=start, end=end, frames=sum(p["type"] == "input_image" for p in visual[0])
                )
            )
    return checks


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
        if arm == "B" and meta[1].get("silent_control", uids[0]) != uids[0]:
            raise ValueError("Different silent control")
        if arm == "C" and meta[1].get("followup_from", uids[0]) != uids[0]:
            raise ValueError("Different follow-up control")
        clips = [sorted((root / uid).glob("source-*")) for uid in uids]
        if not clips[0] or len(clips[0]) != len(clips[1]):
            raise ValueError("Unmatched source count")
        for i, (a, b) in enumerate(zip(*clips, strict=True)):
            for manifest, clip_path in zip(meta, (a, b), strict=True):
                key = digest(clip_path.read_bytes())
                if key not in manifest["inputs"]:
                    raise ValueError("Recording changed after inference")
            if video_digest(a) != video_digest(b):
                raise ValueError("Visual streams differ")
            if i == 0 and (has_audio(a) or not has_audio(b)):
                raise ValueError("Expected silent then narrated input")
            if i > 0 and a.read_bytes() != b.read_bytes():
                raise ValueError("Follow-up clips differ")
            if i == 1 and meta[1].get("followup_from"):
                verify_pair(
                    (root / uids[0] / key / "events.jsonl").read_bytes(),
                    (root / uids[1] / key / "events.jsonl").read_bytes(),
                    meta[1]["followup_digest"],
                )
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
    p.add_argument(
        "--preflight",
        action="store_true",
        help="Check two local video inputs instead of scored reports",
    )
    a = p.parse_args()
    print(json.dumps((preflight if a.preflight else compare)(a.silent, a.narrated), indent=2))
