"""Repeat the local recording experiment on distinct runs with a common protocol."""

import argparse
from pathlib import Path

from blackbox.pipeline import pipeline
from blackbox.protocol import WORK, Run, save

from evaluation.aggregate import aggregate
from evaluation.score import evaluate
from evaluation.seal import seal


def pilot(initial, followups, attempt):
    ids = []
    for arm in "ABC":
        r = Run(arm, attempt=attempt)
        r.meta.update(
            provider="local",
            model="Vision + arithmetic grid",
            title=f"Local {arm} · repeat {attempt}",
        )
        r.stage("offline")
        selected = [] if arm == "A" else [initial] if arm == "B" else [initial, *followups]
        import shutil

        local = []
        for i, p in enumerate(selected):
            dest = r.path / f"source-{i}{p.suffix}"
            shutil.copyfile(p, dest)
            local.append(dest)
        print(arm, r.id, flush=True)
        pipeline(r, local, finish=True)
        ids.append(r.id)
    evaluate(ids)
    return WORK / "private" / ("score-" + "-".join(ids) + ".json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("initial", type=Path)
    parser.add_argument("followups", type=Path, nargs="*")
    parser.add_argument("--repeat", type=int, default=1, choices=range(1, 11))
    args = parser.parse_args()
    if len(args.followups) > 3:
        parser.error("Maximum three follow-ups")
    seal(WORK / "private" / "pilot-v1.json")
    reports = [pilot(args.initial, args.followups, i + 1) for i in range(args.repeat)]
    result = aggregate(reports)
    save(
        WORK / "private" / ("summary-" + reports[0].stem + ".json"),
        dict(**result, reports=[r.name for r in reports]),
    )
    print(result)
