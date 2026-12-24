from types import SimpleNamespace

import pytest
from blackbox.build import Bundle, fixture, frozen, generate
from blackbox.evidence import Events
from blackbox.inference import Spec
from blackbox.pipeline import pipeline, resume
from blackbox.protocol import Limits, Run
from blackbox.provider import Astra


def test_cancel_resume_freeze(tmp_path):
    r = Run("A", root=tmp_path)
    (r.path / "cancel").touch()
    with pytest.raises(InterruptedError):
        pipeline(r, [])
    assert r.meta["state"] == "cancelled"
    restarted = resume(r.id, tmp_path)
    target = pipeline(restarted, [])
    files, meta = frozen(tmp_path, r.id)
    import zipfile

    with zipfile.ZipFile(target) as archive:
        assert {
            "seed.json",
            "seed.py",
            "spec.json",
            "rule-map.json",
            "requirements.txt",
            "openapi.json",
        } <= set(archive.namelist())
    assert files == fixture() and not meta["spent"]
    with pytest.raises(ValueError, match="Frozen"):
        resume(r.id, tmp_path)
    target.chmod(0o600)
    target.write_bytes(target.read_bytes() + b"changed")
    with pytest.raises(ValueError, match="mismatch"):
        frozen(tmp_path, r.id)


def test_repair_path(tmp_path):
    r = Run("A", root=tmp_path)
    inputs = []
    files = fixture()

    def build(cls, prompt):
        inputs.append(prompt)
        return Bundle(
            service=files["service.py"],
            tests=files["test_service.py"]
            if len(inputs) > 1
            else "def test_example(): assert False, 'fixture failure'",
            mapping={},
        )

    generate(r, Spec(entities=[], rules=[], questions=[], transitions=[]), [], build)
    assert len(inputs) == 2 and "fixture failure" in inputs[1]
    assert "pilot-v1" not in inputs[1] and "expected_results" not in inputs[1]
    assert (r.path / "failure-0.txt").is_file()


def test_invalid_source_stops(tmp_path):
    r = Run("A", root=tmp_path, limits=Limits(retries=0))
    with pytest.raises(ValueError):
        generate(
            r,
            Spec(entities=[], rules=[], questions=[], transitions=[]),
            [],
            lambda *_: Bundle(service="", tests="", mapping={}),
        )
    assert not (tmp_path / "private").exists()


def test_cancel_midrequest(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "dummy")
    run = Run("A", True, Limits(cents=2000), tmp_path)

    def create(**kw):
        (run.path / "cancel").touch()
        return SimpleNamespace(usage=SimpleNamespace(input_tokens=10, output_tokens=10))

    with pytest.raises(InterruptedError):
        Astra(run, SimpleNamespace(responses=SimpleNamespace(create=create)))(Events, "test")
    assert run.meta["reserved"] == 0 and run.meta["spent"] > 0


def test_no_real_client_by_default(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "dummy")
    monkeypatch.delenv("BLACKBOX_ALLOW_LIVE", raising=False)
    r = Run("A", True, Limits(cents=2000), tmp_path)
    with pytest.raises(ValueError, match="disabled"):
        Astra(r)


def test_fix_test_helper_collision_only():
    from blackbox.build import repair_test_binding

    tests = "def rejected(api, category, **payload):\n    assert category == 'invalid'\n"
    bundle = Bundle(service="unchanged", tests=tests, mapping={})
    error = TypeError("TypeError: rejected() got multiple values for argument 'category'")
    fixed = repair_test_binding(bundle, error)
    assert fixed.service == bundle.service and fixed.tests == tests.replace(
        "**payload", "/, **payload"
    )
    assert repair_test_binding(fixed, error) is None
    assert repair_test_binding(bundle, ValueError("other error")) is None
