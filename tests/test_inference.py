import pytest
from blackbox.inference import Question, Rule, Spec, compare, infer
from blackbox.protocol import Run


def test_ambiguity(tmp_path):
    run = Run("C", root=tmp_path)
    rows = []

    def model(cls, prompt):
        return Spec(
            entities=[],
            transitions=[],
            rules=[
                Rule(
                    id="r",
                    scope="order",
                    predicate="tier",
                    effect="discount",
                    assumption="",
                    evidence=["e1"],
                    alternatives=[],
                    verify=[],
                    status="tentative" if len(rows) == 1 else "supported",
                    conflicts=["e3"] if len(rows) > 2 else [],
                )
            ],
            questions=[
                Question(rule="r", instructions="repeat above boundary", effort=1, separates=2)
            ]
            if len(rows) == 1
            else [],
        )

    with pytest.raises(ValueError):
        infer(run, rows, model, 0)
    rows.append(
        dict(id="e1", inputs=dict(tier="Gold"), after=dict(subtotal=80000, discount=8000, tax=5940))
    )
    assert infer(run, rows, model, 0).questions
    assert not infer(Run("B", root=tmp_path), rows, model, 0).questions
    initial = compare(rows)["Gold"]["match_count"]
    rows.append(
        dict(
            id="e2", inputs=dict(tier="Gold"), after=dict(subtotal=120000, discount=15240, tax=8643)
        )
    )
    assert not infer(run, rows, model, 1).questions
    assert 0 < compare(rows)["Gold"]["match_count"] < initial
    rows.append(
        dict(id="e3", inputs=dict(tier="Gold"), after=dict(subtotal=120000, discount=100, tax=8643))
    )
    assert infer(run, rows, model, 2).rules[0].status == "contradicted"
    assert compare(rows)["Gold"]["match_count"] == 0


def test_contract_cannot_count_as_observed(tmp_path):
    from blackbox.pipeline import Offline

    run = Run("A", root=tmp_path)
    proposal = Offline("A")(Spec, "")
    proposal.rules[0].status = "supported"
    proposal.rules[0].assumption = ""
    rule = infer(run, [], lambda *_: proposal, 0).rules[0]
    assert rule.status == "unknown"
    assert rule.effect in rule.assumption


def test_retired_and_replacement_are_distinct():
    from blackbox.inference import distinguish_history
    from blackbox.pipeline import Offline

    proposal = Offline("C")(Spec, "")
    old = proposal.rules[0]
    prior = proposal.model_dump()
    old.status = "contradicted"
    old.conflicts = ["counterexample"]
    proposal.rules.append(
        old.model_copy(update=dict(status="supported", evidence=["counterexample"], conflicts=[]))
    )
    distinguish_history(proposal, prior, 1)
    assert [r.id for r in proposal.rules] == ["discount@retired-1", "discount"]
    assert proposal.questions[0].rule == "discount"
