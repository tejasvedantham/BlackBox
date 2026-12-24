"""Independent private checkpoint checks for Meridian silent walkthroughs."""

import argparse
import json
import re

from blackbox.evidence import media
from blackbox.protocol import WORK, save

# Manually specified action family and visible screen, in script order.
LABELS = [
    ("Orders", "Inspect"),
    ("Customers", "Saved"),
    ("Customers", "Saved"),
    ("Customers", "Saved"),
    ("Inventory", "Saved"),
    ("Inventory", "Saved"),
    ("New order", "Quote Standard"),
    ("New order", "Quote Silver"),
    ("New order", "Quote Gold"),
    ("New order", "Insufficient stock"),
    ("New order", "Quote Gold"),
    ("Orders", "Order confirmed"),
    ("Inventory", "Inspect"),
    ("Orders", "Order cancelled"),
    ("Inventory", "Inspect"),
    ("New order", "Quote Gold"),
    ("New order", "Quote Gold"),
    ("Orders", "Order confirmed"),
    ("Inventory", "Inspect"),
    ("Orders", "Inspect"),
]


def normalized(value):
    return re.sub("[^a-z0-9]", "", value.lower())


def matches(mark, after):
    value = mark["value"]
    if value.startswith("$") and "total" in after:
        return value == f"${after['total'] / 100:,.2f}"
    if value.isdigit():
        # A matching count on a different product is not a recovery.
        target = "available-1" if mark["action"] == "Inspect remaining lamps" else "available-0"
        return str(after.get(target)) == value
    return normalized(value) in normalized(str(after.get("visible", "")))


def check(folder, marks):
    source = next(folder.glob("source-0.*"))
    info = media(source)
    artifacts = folder / info["digest"]
    events = [json.loads(s) for s in (artifacts / "events.jsonl").read_text().splitlines()]
    index = json.loads((artifacts / "evidence-index.json").read_text())
    byid = {r["id"]: r for r in events}
    for rid, entry in index.items():
        assert entry["source"] == info["digest"] and rid == entry["event"]
        assert (
            0
            <= entry["start_ms"]
            == byid[rid]["start_ms"]
            < entry["end_ms"]
            == byid[rid]["end_ms"]
            <= info["duration"]
        )
    assert set(byid) == set(index)
    results = []
    for (screen, action), mark in zip(LABELS, marks, strict=True):
        nearby = [r for r in events if mark["at"] - 2500 <= r["start_ms"] <= mark["at"] + 6000]
        actions = [
            r
            for r in nearby
            if r["screen"] == screen and r["action"].lower().startswith(action.lower())
        ]
        matching = []
        for row in actions:
            if matches(mark, row["after"]):
                matching.append(row["id"])
        results.append(
            {
                **mark,
                "matches": matching,
                "outcome": "matched" if matching else "transcription" if actions else "missed",
            }
        )
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run")
    args = p.parse_args()
    results = check(WORK / args.run, json.loads((WORK / "private" / "marks.json").read_text()))
    save(WORK / "private" / f"checkpoints-{args.run}.json", results)
    print(sum(bool(r["matches"]) for r in results), "/", len(results))
    for r in results:
        if not r["matches"]:
            print(r["action"], r["outcome"])
