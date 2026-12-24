import json
import subprocess
from types import SimpleNamespace as NS

import pytest
from blackbox.evidence import Event, Events, Screens, extract, media
from blackbox.protocol import Limits, Run
from blackbox.provider import Astra


def video(tmp_path):
    path = tmp_path / "probe.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=blue:size=320x200:duration=2",
            str(path),
        ],
        check=True,
    )
    return path


def event(**kw):
    return Event(
        **(
            dict(
                screen="Sale",
                action="select",
                inputs={},
                before={},
                after={"total": 100},
                start_ms=200,
                end_ms=1500,
                unreadable=[],
            )
            | kw
        )
    )


def test_extract(tmp_path):
    path = video(tmp_path)
    r = Run("B", root=tmp_path)
    events = extract(
        r,
        path,
        lambda cls, *args: (
            Screens(screens=[]) if cls == Screens else Events(events=[event(), event()])
        ),
    )
    assert len(events) == 1
    folder = r.path / media(path)["digest"]
    assert (
        json.loads((folder / "evidence-index.json").read_text())[events[0]["id"]]["start_ms"] == 200
    )
    with pytest.raises(ValueError):
        event(after={"total": "$2"})
    with pytest.raises(ValueError):
        extract(
            r,
            path,
            lambda cls, *args: (
                Screens(screens=[]) if cls == Screens else Events(events=[event(end_ms=3000)])
            ),
        )


def test_hosted(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "fixture")
    run = Run("B", True, Limits(cents=2000), tmp_path)
    path = video(tmp_path)
    run.meta["inputs"][media(path)["digest"]] = {}
    calls = []

    def reply(**kw):
        calls.append(kw)
        return NS(
            status="completed",
            usage=NS(input_tokens=100, output_tokens=300),
            output=[NS(type="video_read_call")],
            output_text=Events(events=[event()]).model_dump_json(),
        )

    removed = []
    client = NS(
        files=NS(create=lambda **kw: NS(id="tmp"), delete=lambda id, **kw: removed.append(id)),
        responses=NS(create=reply),
    )
    ask = Astra(run, client)
    for _ in range(2):
        assert ask(Events, "test", path).events[0] == event()
    assert removed == ["tmp"] and len(calls) == 1 and run.meta["spent"] == 2
    assert calls[0]["input"][0]["content"][0]["file_id"] == "tmp"


def test_checkpoint_product_and_missing_text():
    from evaluation.evidence_check import matches

    mark = {"action": "Inspect restored stock", "value": "12"}
    assert not matches(mark, {"available-0": 7, "available-1": 12})
    assert matches(mark, {"available-0": 12})
    assert not matches({"value": "Saved example"}, {})


def test_paired_observations(tmp_path):
    from blackbox.evidence import paired

    path = video(tmp_path)
    b = Run("B", root=tmp_path)
    rows = extract(
        b, path, lambda cls, *_: Screens(screens=[]) if cls == Screens else Events(events=[event()])
    )
    (b.path / "spec-0.json").write_text("private")
    c = Run("C", root=tmp_path)
    assert paired(c, path, b.id) == rows
    assert not (c.path / "spec-0.json").exists()
    assert paired(c, path, b.id) == rows
    (c.path / media(path)["digest"] / "events.jsonl").write_bytes(b"")
    with pytest.raises(ValueError, match="changed"):
        paired(c, path, b.id)
    with pytest.raises(ValueError):
        paired(b, path, c.id)
