import pytest
from blackbox.protocol import Run, Limits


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
    with pytest.raises(ValueError, match="Missing"):
        Run("A", True, root=tmp_path)
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    with pytest.raises(ValueError, match="budget"):
        Run("B", True, root=tmp_path)
