"""Host-side scoring. Send only the next public action to a fresh service per case."""

import argparse
import json
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from blackbox.build import frozen
from blackbox.protocol import WORK, digest, save
from blackbox.sandbox import IMAGE, Sandbox

EXTENDED_DIGEST = "b4f3fb746b3068bd8115faf8426977869a764ced445ed6e3afcfdbfba51d4cc0"
PILOT_DIGEST = "81d895981cf2297c0c39f1265df37b84c2e131a0e8a1e8177ee14dc999003dbf"


def evaluate_one(files, case, expected):
    from .seal import trace

    try:
        with Sandbox(files, seconds=25) as container:
            actual = trace(container.call, case["steps"])
        for i, (a, b) in enumerate(zip(actual, expected, strict=True)):
            if a != b:
                return dict(
                    step=i, actions=case["steps"][: i + 1], expected=b, actual=a, rule=case["rule"]
                )
    except (TimeoutError, RuntimeError, ValueError, TypeError, KeyError, BrokenPipeError) as ex:
        return {"error": type(ex).__name__, "rule": case["rule"]}
    return None


def verify_pair(source, paired, fingerprint):
    # The copy must be byte-identical to the original digest. Re-reading
    # typed cache entries may sort nested object keys in the source log.
    if digest(paired) != fingerprint:
        raise ValueError("Mismatched paired digest")

    def canonical(payload):
        return [json.dumps(json.loads(line), sort_keys=True) for line in payload.splitlines()]

    if canonical(source) != canonical(paired):
        raise ValueError("Mismatched paired observations")


def evaluate(ids, root=WORK):
    arms = [frozen(root, idx) for idx in ids]
    extended = bool(arms[0][1].get("extended"))
    if any(bool(m.get("extended")) != extended for _, m in arms):
        raise ValueError("Different protocols")
    path = root / "private" / ("extended-v1.json" if extended else "pilot-v1.json")
    if digest(path.read_bytes()) != (EXTENDED_DIGEST if extended else PILOT_DIGEST):
        raise ValueError("Wrong pilot seal")
    suite = json.loads(path.read_text())
    manifests = [m for _, m in arms]
    briefs = {m["inputs"]["brief"] for m in manifests}
    if len(briefs) != 1:
        raise ValueError("Mismatched briefs")
    if manifests[0]["provider"] != "fixture":
        a, b, c = [set(m["inputs"]) - {"brief"} for m in manifests]
        if a or len(b) != 1 or not b <= c or len(c) > 4:
            raise ValueError("Incompatible recording sets")
    if [m["arm"] for _, m in arms] != list("ABC"):
        raise ValueError("Require frozen A, B and C in order")
    if (
        len(
            {
                json.dumps(
                    [m[k] for k in ("provider", "model", "prompt_version", "limits", "lock")]
                )
                for _, m in arms
            }
        )
        != 1
    ):
        raise ValueError("Experiment settings differ")
    if origin := manifests[2].get("paired_from"):
        if origin != ids[1]:
            raise ValueError("Mismatched paired B run")
        initial = next(iter(set(manifests[1]["inputs"]) - {"brief"}))
        verify_pair(
            (root / ids[1] / initial / "events.jsonl").read_bytes(),
            (root / ids[2] / initial / "events.jsonl").read_bytes(),
            manifests[2]["paired_digest"],
        )
    subprocess.run(["docker", "image", "inspect", IMAGE], stdout=subprocess.DEVNULL, check=True)
    report = {"provider": arms[0][1]["provider"], "denominator": len(suite["cases"]), "arms": {}}
    previous = None
    for files, meta in arms:
        with ThreadPoolExecutor(3) as pool:
            results = list(
                pool.map(
                    lambda c, files=files: evaluate_one(files, c, suite["expected"][c["id"]]),
                    suite["cases"],
                )
            )
        failures = {c["id"]: res for c, res in zip(suite["cases"], results) if res}
        passes = {c["id"] for c in suite["cases"]} - failures.keys()
        summary = {}
        for field in ["group", "visibility"]:
            totals = Counter(c[field] for c in suite["cases"])
            scores = Counter(c[field] for c in suite["cases"] if c["id"] in passes)
            summary[field] = {k: [scores[k], v] for k, v in totals.items()}
        if any("error" in result for result in failures.values()):
            subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL, check=True)
        spec = json.loads((root / meta["id"] / f"spec-{meta['revision']}.json").read_text())
        summary.update(
            id=meta["id"],
            passed=len(passes),
            paired_from=meta.get("paired_from"),
            first_divergences=failures,
            contract_failures=[
                k for k, v in failures.items() if v.get("actual") == {"error": "unsupported"}
            ],
            contradicted=[r["id"] for r in spec["rules"] if r["status"] == "contradicted"],
            failed_rules=sorted({v["rule"] for v in failures.values()}),
            evidence_minutes=round(
                sum(
                    x["duration"]
                    for x in meta["inputs"].values()
                    if isinstance(x, dict) and "duration" in x
                )
                / 60000,
                2,
            ),
            unknown=[r["id"] for r in spec["rules"] if r["status"] == "unknown"],
            estimated_cents=meta["spent"],
            elapsed=meta["elapsed_seconds"],
            followups=meta["revision"],
            usage=meta.get("usage", []),
        )
        if previous is not None:
            summary.update(
                delta=len(passes) - len(previous),
                regressions=sorted(previous - passes),
                improvements=sorted(passes - previous),
            )
        previous = passes
        report["arms"][meta["arm"]] = summary
        print(meta["provider"], meta["arm"], len(passes), "/", report["denominator"], flush=True)
    report["gate"] = (
        report["provider"] + " baseline only"
        if report["provider"] != "live"
        else "extended descriptive only"
        if extended
        else report["arms"]["C"]["passed"] >= max(30, report["arms"]["A"]["passed"] + 4)
    )
    save(root / "private" / ("score-" + "-".join(ids) + ".json"), report)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("ids", nargs=3)
    evaluate(p.parse_args().ids)
