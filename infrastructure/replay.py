"""Create a portable offline replay without recordings, prompts, keys or withheld inputs."""

import argparse
import json
import zipfile
from pathlib import Path

from blackbox.build import frozen
from blackbox.protocol import WORK, digest
from blackbox.sandbox import Sandbox


def export(ids, target, synthetic_live=False):
    report = json.loads((WORK / "private" / ("score-" + "-".join(ids) + ".json")).read_text())
    if report["provider"] == "live" and not synthetic_live:
        raise ValueError("Confirm all recordings and observations are synthetic")
    summaries = {}
    with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED) as out:
        for arm, uid in zip("ABC", ids, strict=True):
            files, m = frozen(WORK, uid)
            if (
                arm != m["arm"]
                or m["provider"] != report["provider"]
                or report["arms"][arm]["id"] != uid
                or report["denominator"] != (150 if m.get("extended") else 40)
            ):
                raise ValueError("Expected matching synthetic runs")
            src = WORK / uid
            section = report["arms"][arm]
            summaries[arm] = {
                k: section[k] for k in ("passed", "group", "visibility", "elapsed", "followups")
            }
            summaries[arm].update(id=uid, digest=m["output_digest"])
            out.write(WORK / "private" / "exports" / (uid + ".zip"), arm + "/backend.zip")
            for i in range(m["revision"] + 1):
                out.write(src / f"spec-{i}.json", f"{arm}/spec-{i}.json")
                out.write(src / f"diff-{i}.json", f"{arm}/diff-{i}.json")
            for folder in sorted(src.glob("*/events.jsonl")):
                out.write(folder, arm + "/" + folder.parent.name + ".jsonl")
        out.writestr(
            "summary.json",
            json.dumps(
                dict(provider=report["provider"], total=report["denominator"], arms=summaries),
                indent=2,
            ),
        )
    return digest(target.read_bytes())


def verify(path):
    import io

    with zipfile.ZipFile(path) as z:
        summary = json.loads(z.read("summary.json"))
        for arm in "ABC":
            if digest(z.read(arm + "/backend.zip")) != summary["arms"][arm]["digest"]:
                raise ValueError("Digest mismatch")
            with zipfile.ZipFile(io.BytesIO(z.read(arm + "/backend.zip"))) as backend:
                files = {k: backend.read(k).decode() for k in ("service.py", "test_service.py")}
                with Sandbox(files) as service:
                    if service.call("snapshot").get("orders") != []:
                        raise ValueError("Replay startup failed")
            print(arm, summary["arms"][arm]["passed"], "/", summary["total"], summary["provider"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("file", type=Path)
    p.add_argument("--export", nargs=3)
    p.add_argument("--synthetic-live", action="store_true")
    args = p.parse_args()
    if args.export:
        print(export(args.export, args.file, args.synthetic_live))
    verify(args.file)
