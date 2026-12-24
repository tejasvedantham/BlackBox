"""Evidence-backed rules and deterministic comparisons of proposed calculations."""

import json
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal
from itertools import product
from typing import Literal

from pydantic import Field

from .evidence import Schema
from .protocol import BRIEF, contract, save


class Rule(Schema):
    id: str
    scope: str
    predicate: str
    effect: str
    evidence: list[str]
    conflicts: list[str]
    alternatives: list[str]
    status: Literal["supported", "tentative", "contradicted", "unknown"]
    assumption: str
    verify: list[str]


class Transition(Schema):
    entity: str
    action: str
    preconditions: list[str]
    outcome: str
    effects: list[str]
    counterexamples: list[str]
    evidence: list[str]


class Question(Schema):
    rule: str
    instructions: str
    separates: int = Field(ge=1)
    effort: int = Field(ge=1)


class Entity(Schema):
    name: str
    fields: dict[str, str]
    relationships: list[str]
    ambiguous_joins: list[str]
    evidence: list[str]


class Spec(Schema):
    entities: list[Entity]
    rules: list[Rule]
    transitions: list[Transition]
    questions: list[Question]


def compare(rows):
    """Narrow arithmetic cross-check, never consult reference code or private cases."""
    findings = {}
    for tier in ("Gold", "Silver", "Standard"):
        observed = [
            r
            for r in rows
            if (r["inputs"] | r["after"]).get("tier") == tier
            and {"subtotal", "discount", "tax"} <= r["after"].keys()
        ]
        if not observed:
            continue

        def fits(
            rate, extra, cutoff, inclusive, sequential, post, tax, rounding, observed=observed
        ):
            def pct(n, bp):
                return int((Decimal(n) * bp / 10000).quantize(Decimal(1), rounding=rounding))

            for row in observed:
                o = row["after"]
                s = o["subtotal"]
                d = pct(s, rate)
                if s > cutoff or inclusive and s == cutoff:
                    d += pct(s - d if sequential else s, extra)
                if d != o["discount"] or pct(s - d if post else s, tax) != o["tax"]:
                    return False
            return True

        cutoffs = {0, 50000, 100000, 150000, 200000}
        candidates = [
            dict(
                zip(
                    [
                        "tier_bp",
                        "extra_bp",
                        "cutoff_cents",
                        "inclusive",
                        "sequential",
                        "tax_after",
                        "tax_bp",
                        "rounding",
                    ],
                    args,
                )
            )
            for args in product(
                [0, 250, 500, 750, 1000, 1500],
                [0, 200, 300, 500],
                sorted(cutoffs),
                [False, True],
                [False, True],
                [False, True],
                [0, 500, 750, 800, 825, 850, 1000],
                [ROUND_HALF_UP, ROUND_HALF_EVEN],
            )
            if fits(*args)
        ]
        findings[tier] = dict(
            evidence=[r["id"] for r in observed],
            match_count=len(candidates),
            possible={k: sorted({c[k] for c in candidates}) for k in candidates[0]}
            if candidates
            else {},
            examples=candidates[:4],
        )
    return findings


def distinguish_history(spec, previous, revision):
    """Retain a rejected earlier rule separately from its unique active replacement."""
    if not revision:
        return
    for prior in previous.get("rules", []):
        matches = [r for r in spec.rules if r.id == prior["id"]]
        if len(matches) != 2:
            continue
        retired = [r for r in matches if r.status == "contradicted" and r.conflicts]
        active = [
            r for r in matches if r.status != "contradicted" and not r.conflicts and r.evidence
        ]
        if len(retired) == len(active) == 1:
            retired[0].id += f"@retired-{revision}"


def infer(run, rows, ask, revision):
    run.stage("inferring")
    known = {r["id"] for r in rows}
    previous = json.loads((run.path / f"spec-{revision - 1}.json").read_text()) if revision else {}
    checks = compare(rows)
    save(run.path / f"arithmetic-{revision}.json", checks)
    prompt = (
        BRIEF
        + "\n"
        + contract(run)
        + """
Propose a versioned relational model and lifecycle from these observations. Include failed actions.
Use only exact event IDs in evidence, conflicts and counterexamples. Distinguish inferred designs
from facts. Preserve rule IDs across revisions. Record explicit assumptions when evidence is absent.
Reopen contradicted rules. Compare hypotheses and suggest low-effort controlled follow-ups to
discriminate alternatives. Arithmetic checks use a limited grid and never prove unique rules.
"""
        + json.dumps(dict(previous=previous, events=rows, arithmetic=checks))
    )
    spec = ask(Spec, prompt)
    distinguish_history(spec, previous, revision)
    ids = {r.id for r in spec.rules}
    if len(ids) != len(spec.rules):
        raise ValueError("Duplicate rules")
    for obj in [*spec.rules, *spec.entities, *spec.transitions]:
        if (
            set(obj.evidence + getattr(obj, "conflicts", []) + getattr(obj, "counterexamples", []))
            - known
        ):
            raise ValueError("Unlinked evidence")
    for r in spec.rules:
        if r.conflicts:
            r.status = "contradicted"
        elif not r.evidence:
            # Public contract statements are not empirical observations.
            if r.status == "supported" or not r.assumption.strip():
                r.status = "unknown"
            if not r.assumption.strip():
                r.assumption = "Unverified proposal without recorded evidence: " + r.effect
    if any(q.rule not in ids for q in spec.questions):
        raise ValueError("Unlinked question")
    if run.meta["arm"] != "C" or revision >= 3:
        spec.questions = []
    spec.questions.sort(key=lambda q: -q.separates / q.effort)
    old = {r["id"]: r for r in previous.get("rules", [])}
    changes = {
        r.id: dict(before=old.get(r.id), after=r.model_dump())
        for r in spec.rules
        if old.get(r.id) != r.model_dump()
    }
    changes.update({k: dict(before=old[k], after=None) for k in old.keys() - ids})
    if revision and not changes:
        spec.questions = []
    save(run.path / f"diff-{revision}.json", changes)
    save(run.path / f"spec-{revision}.json", spec.model_dump())
    run.meta["revision"] = revision
    run.stage("awaiting-evidence" if spec.questions else "specified")
    return spec
