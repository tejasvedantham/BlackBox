"""Aggregate independent repeats without cherry-picking successful runs."""

import argparse
import json
import statistics
from pathlib import Path


def aggregate(paths):
    reports = [json.loads(p.read_text()) for p in paths]
    if not reports:
        raise ValueError("Select at least one report")
    if len({(r["provider"], r["denominator"]) for r in reports}) != 1:
        raise ValueError("Do not mix providers or suites")
    ids = [a["id"] for r in reports for a in r["arms"].values()]
    if len(set(ids)) != len(ids):
        raise ValueError("Repeated run ID")

    def series(values):
        return dict(
            values=values,
            median=statistics.median(values),
            minimum=min(values),
            maximum=max(values),
        )

    scores = {arm: series([r["arms"][arm]["passed"] for r in reports]) for arm in "ABC"}
    deltas = {
        f"{x}-{y}": series([r["arms"][x]["passed"] - r["arms"][y]["passed"] for r in reports])
        for x, y in [("B", "A"), ("C", "B")]
    }
    return dict(
        provider=reports[0]["provider"],
        denominator=reports[0]["denominator"],
        repeats=len(paths),
        scores=scores,
        deltas=deltas,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("reports", type=Path, nargs="+")
    print(json.dumps(aggregate(parser.parse_args().reports), indent=2))
