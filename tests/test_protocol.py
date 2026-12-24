import pytest
from blackbox.protocol import Limits, Run


@pytest.mark.parametrize("arm", "ABC")
def test_runs(tmp_path, arm):
    r = Run(arm, root=tmp_path, limits=Limits(cents=10))
    r.reserve(8)
    r.settle(5, 8)
    with pytest.raises(ValueError):
        r.reserve(6)
    (r.path / "cancel").touch()
    with pytest.raises(InterruptedError):
        r.check()


def test_live(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr("blackbox.protocol.key", lambda: "")
    with pytest.raises(ValueError, match="Missing"):
        Run("A", True, root=tmp_path)
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    monkeypatch.setattr("blackbox.protocol.key", lambda: "test")
    with pytest.raises(ValueError, match="budget"):
        Run("B", True, root=tmp_path)


def test_env_local(tmp_path, monkeypatch):
    import os

    from blackbox.credentials import key

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    env = tmp_path / ".env.local"
    env.write_text('export OPENAI_API_KEY="example-only"\n')
    assert key(env) == "example-only" and not os.getenv("OPENAI_API_KEY")
    monkeypatch.setenv("OPENAI_API_KEY", "override")
    assert key(env) == "override"


def test_batch(tmp_path):
    from blackbox.budget import Ledger

    x = Ledger(tmp_path, "pilot", 25)
    y = Ledger(tmp_path, "pilot", 25)
    t = x.hold(18)
    with pytest.raises(ValueError):
        y.hold(18)
    x.charge(t, 3)
    y.hold(18)
    with pytest.raises(ValueError):
        x.hold(5)


def test_total_across_batches(tmp_path):
    from blackbox.budget import Ledger

    x = Ledger(tmp_path, "one", 2000)
    y = Ledger(tmp_path, "two", 3000)
    token = x.hold(1824)
    with pytest.raises(ValueError, match="Application-wide"):
        y.hold(177)
    x.charge(token, 12)
    y.hold(1988)
    with pytest.raises(ValueError, match="Application-wide"):
        x.hold(1)


def test_budget_summary(tmp_path):
    from blackbox.budget import Ledger, summary

    assert summary(tmp_path)["available_cents"] == 2000
    ledger = Ledger(tmp_path, "test", 2000)
    token = ledger.hold(1734)
    assert summary(tmp_path)["available_cents"] == 266
    ledger.charge(token, 25)
    assert summary(tmp_path)["available_cents"] == 1975
