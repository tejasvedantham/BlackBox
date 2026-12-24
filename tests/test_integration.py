"""End-to-end hosted contract with an in-memory provider. No remote requests."""

import json
from types import SimpleNamespace as Object

from blackbox import pipeline
from blackbox.build import fixture, frozen
from blackbox.protocol import Limits, Run
from blackbox.provider import Astra
from test_evidence import video


def test_recording_to_frozen_backend(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-credential")
    monkeypatch.setenv("BLACKBOX_ALLOW_LIVE", "0")
    source = video(tmp_path)
    run = Run("B", True, Limits(cents=2500), tmp_path)
    requests = []
    removed = []
    files = fixture()

    def reply(**request):
        name = json.loads(request["instructions"].split("schema: ", 1)[1])["title"]
        prompt = request["input"][0]["content"][-1]["text"].removesuffix("\nReturn JSON only.")
        requests.append(name)
        assert all(
            token not in prompt
            for token in ["synthetic-credential", "private/", "reference-app/", "pilot-v1.json"]
        )
        if name == "Screens":
            data = {
                "screens": [
                    dict(
                        label="Checkout",
                        fields=["total"],
                        actions=["edit"],
                        start_ms=0,
                        end_ms=2000,
                    )
                ]
            }
        elif name == "Events":
            data = {
                "events": [
                    dict(
                        screen="Checkout",
                        action="edit",
                        start_ms=500,
                        end_ms=1500,
                        inputs={"quantity": 1},
                        before={},
                        after={"total": 200},
                        unreadable=[],
                    )
                ]
            }
        elif name == "Spec":
            event = json.loads(prompt[prompt.index('{"previous"') :])["events"][0]
            data = dict(
                entities=[],
                transitions=[],
                questions=[],
                rules=[
                    dict(
                        id="subtotal",
                        scope="checkout",
                        predicate="edit",
                        effect="Recompute price",
                        evidence=[event["id"]],
                        conflicts=[],
                        alternatives=[],
                        status="tentative",
                        assumption="Unit pricing",
                        verify=["Double quantity"],
                    )
                ],
            )
        elif name == "Bundle":
            data = dict(
                service=files["service.py"],
                tests=files["test_service.py"],
                mapping={"subtotal": "dispatch"},
            )
        else:
            raise AssertionError(name)
        return Object(
            status="completed",
            usage=Object(input_tokens=300, output_tokens=500),
            output=[Object(type="video_read_call")] if request["tools"] else [],
            output_text=json.dumps(data),
        )

    client = Object(
        files=Object(
            create=lambda **kw: Object(id="test-file"), delete=lambda id, **kw: removed.append(id)
        ),
        responses=Object(create=reply),
    )
    monkeypatch.setattr(pipeline, "Astra", lambda r: Astra(r, client))
    target = pipeline.pipeline(run, [source])
    assert requests == ["Screens", "Events", "Spec", "Bundle"]
    assert removed == ["test-file"] * 2
    assert frozen(tmp_path, run.id)[0] == files
    assert target.is_file() and run.meta["reserved"] == 0


def test_live_resume_preserves_proposal(tmp_path, monkeypatch):
    from blackbox.inference import Spec
    from blackbox.protocol import save

    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-credential")
    run = Run("C", True, Limits(cents=2000), tmp_path)
    proposal = pipeline.Offline("C")(Spec, "")
    save(run.path / "spec-0.json", proposal.model_dump())
    run.meta["revision"] = 0
    run.stage("awaiting-evidence")
    monkeypatch.setattr(pipeline, "Astra", lambda r: None)
    monkeypatch.setattr(pipeline, "extract", lambda *_: [])
    assert pipeline.pipeline(run, [video(tmp_path)]) is None
