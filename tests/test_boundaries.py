from types import SimpleNamespace as NS

import pytest
from blackbox.evidence import Events
from blackbox.inference import Rule, Spec, infer
from blackbox.pipeline import pipeline
from blackbox.protocol import Limits, Run
from blackbox.provider import Astra
from test_evidence import video


def test_zero_observations(tmp_path):
    r = Run("A", root=tmp_path)
    with pytest.raises(ValueError, match="cannot receive video"):
        pipeline(r, [tmp_path / "x.mp4"])
    assert r.meta["calls"] == 0


def test_no_evidence_cannot_be_supported(tmp_path):
    r = Run("A", root=tmp_path)
    fake = Spec(
        entities=[],
        transitions=[],
        questions=[],
        rules=[
            Rule(
                id="R",
                scope="X",
                predicate="X",
                effect="X",
                evidence=[],
                conflicts=[],
                alternatives=[],
                status="supported",
                assumption="default",
                verify=[],
            )
        ],
    )
    rule = infer(r, [], lambda *_: fake, 0).rules[0]
    assert rule.status == "unknown" and rule.assumption == "default"


def test_upload_failure_has_cleanup(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "fake")
    r = Run("B", True, Limits(cents=2500), tmp_path)
    denied = video(tmp_path)
    client = NS()
    ask = Astra(r, client)
    with pytest.raises(ValueError, match="Unapproved"):
        ask(Events, "test", denied)
    assert r.meta["calls"] == 0
    source = r.path / "source-0.mp4"
    denied.rename(source)
    removed = []
    client.files = NS(
        create=lambda **kw: NS(id="sample"), delete=lambda id, **kw: removed.append(id)
    )
    client.responses = NS(
        create=lambda **kw: NS(
            status="completed", usage=NS(input_tokens=10, output_tokens=20), output=[]
        )
    )
    with pytest.raises(ValueError, match="Video read not confirmed"):
        ask(Events, "test", source)
    assert removed == ["sample"] and "remote_file" not in r.meta


def test_pause_excludes_wait(tmp_path, monkeypatch):
    r = Run("C", root=tmp_path, limits=Limits(seconds=5))
    t = r.meta["started"]
    monkeypatch.setattr("blackbox.protocol.time.time", lambda: t + 2)
    r.stage("awaiting-evidence")
    monkeypatch.setattr("blackbox.protocol.time.time", lambda: t + 100)
    r.stage("indexing")
    assert r.elapsed() == 2
    monkeypatch.setattr("blackbox.protocol.time.time", lambda: t + 103)
    with pytest.raises(TimeoutError):
        r.check()
