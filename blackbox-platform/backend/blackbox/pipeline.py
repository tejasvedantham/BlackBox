import json
import subprocess

from .build import Bundle, fixture, generate
from .evidence import Events, extract, media
from .inference import Entity, Question, Rule, Spec, Transition, infer
from .protocol import WORK, Limits, Run, save
from .provider import Astra, CreditExhausted


class Offline:
    """Fixed development observations, never presented as video-derived."""

    def __init__(self, arm):
        self.arm = arm

    def __call__(self, cls, prompt):
        if cls is Spec:
            return Spec(
                entities=[
                    Entity(
                        name=n,
                        fields={"id": "string"},
                        relationships=rels,
                        ambiguous_joins=[],
                        evidence=[],
                    )
                    for n, rels in [("Customer", ["Order"]), ("Product", ["Order"]), ("Order", [])]
                ],
                rules=[
                    Rule(
                        id="discount",
                        scope="Order",
                        predicate="All tiers",
                        effect="No discount",
                        evidence=[],
                        conflicts=[],
                        alternatives=["Tier-specific rates"],
                        status="unknown",
                        assumption="Zero rate for offline plumbing only",
                        verify=["Change customer tier"],
                    )
                ],
                questions=[
                    Question(
                        rule="discount",
                        instructions="Compare two customer tiers at the same quantity.",
                        separates=2,
                        effort=1,
                    )
                ],
                transitions=[
                    Transition(
                        entity="Order",
                        action="cancel",
                        preconditions=["Confirmed"],
                        outcome="Cancelled",
                        effects=["Release stock"],
                        counterexamples=[],
                        evidence=[],
                    )
                ],
            )
        if cls is Bundle:
            f = fixture()
            return Bundle(
                service=f["service.py"],
                tests=f["test_service.py"],
                mapping={"discount": "dispatch"},
            )
        raise ValueError("Offline fixtures do not analyze video")


def pipeline(run, paths, finish=False):
    try:
        arm = run.meta["arm"]
        local = run.meta["provider"] == "local"
        live = run.meta["provider"] == "live"
        if arm == "A" and paths:
            raise ValueError("A cannot receive video")
        if arm != "C" and len(paths) > 1 or len(paths) > 4:
            raise ValueError("Too many recordings")
        if (live or local) and arm != "A" and not paths:
            raise ValueError("Recording required")
        if not local and not live and paths:
            raise ValueError("Fixture mode cannot inspect recordings")
        from .local import Local

        ask = Astra(run) if live else Local(run) if local else Offline(arm)
        rows = []
        for i, path in enumerate(paths or [None]):
            if i == 0 and path and run.meta.get("paired_from"):
                from .evidence import paired

                rows.extend(paired(run, path, run.meta["paired_from"]))
            elif i == 1 and path and run.meta.get("followup_from"):
                from .evidence import paired

                rows.extend(paired(run, path, run.meta["followup_from"], followup=True))
            elif path:
                rows.extend(ask.extract(path) if local else extract(run, path, ask))
            elif not live and not local and arm != "A":
                rows = [
                    {
                        "id": "sample",
                        "screen": "Orders",
                        "action": "cancel",
                        "inputs": {},
                        "before": {"status": "Confirmed"},
                        "after": {"status": "Cancelled"},
                        "start_ms": 0,
                        "end_ms": 1000,
                        "unreadable": [],
                    }
                ]
                save(run.path / "fixture-events.json", rows)
            saved = run.path / f"spec-{i}.json"
            if live and saved.exists() and i <= run.meta.get("revision", -1):
                # Completed revisions are the exact proposals the operator saw.
                # Only append new evidence. Never regenerate old questions on resume.
                spec = Spec.model_validate_json(saved.read_bytes())
                valid = {row["id"] for row in rows}
                if any(
                    set(item.evidence) - valid
                    for item in [*spec.entities, *spec.rules, *spec.transitions]
                ):
                    raise ValueError("Evidence changed since saved revision")
                run.stage("restored-revision", str(i))
                if spec.questions:
                    run.stage("awaiting-evidence")
            else:
                spec = infer(run, rows, ask, i)
            if not spec.questions:
                break
        if (live or local) and spec.questions and not finish:
            return None
        return generate(run, spec, rows, ask)
    except CreditExhausted:
        run.stage("credit-exhausted", "credit_balance_exhausted")
        raise
    except Exception as exc:
        run.stage(
            "cancelled" if isinstance(exc, InterruptedError) else "failed", type(exc).__name__
        )
        raise


def resume(run_id, root=WORK):
    if len(run_id) != 32 or not all(c in "0123456789abcdef" for c in run_id):
        raise ValueError("Invalid run")
    r = Run.__new__(Run)
    r.path = root / run_id
    r.id = run_id
    r.meta = json.loads((r.path / "manifest.json").read_text())
    if r.meta["state"] == "frozen":
        raise ValueError("Frozen run")
    r.limits = Limits(**r.meta["limits"])
    (r.path / "cancel").unlink(missing_ok=True)
    return r


def probe(run):
    path = run.path / "probe.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=red:size=320x240:d=1",
            "-f",
            "lavfi",
            "-i",
            "color=blue:size=320x240:d=1",
            "-filter_complex",
            "[0:v][1:v]concat=n=2:v=1:a=0",
            "-c:v",
            "libx264",
            str(path),
        ],
        check=True,
    )
    run.meta["inputs"][media(path)["digest"]] = media(path)
    batch = Astra(run)(
        Events, "Report the color change as one event. Use milliseconds and after.color.", path
    )
    if not any(
        abs(e.start_ms - 1000) < 300 and e.after.get("color", "").lower() == "blue"
        for e in batch.events
    ):
        raise ValueError("Probe did not observe color transition")
    run.stage("probe-passed")
