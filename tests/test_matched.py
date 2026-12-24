import struct
from types import SimpleNamespace

import pytest
from blackbox import matched
from blackbox.evidence import Events
from blackbox.protocol import Run, save


def test_matched_tail(monkeypatch, tmp_path):
    a, b = (Run("B", root=tmp_path) for _ in range(2))
    a.meta.update(extended=True, inputs={"src": {"digest": "src"}})
    a.stage("indexing")
    (a.path / "source-0.mp4").touch()
    b.meta.update(extended=True, silent_control=a.id)
    save(a.path / "sample.json", {"events": []})
    monkeypatch.setattr(
        matched,
        "media",
        lambda p: (
            {"digest": "src"}
            if p.name.startswith("source")
            else {"duration": 1000, "digest": "abc"}
        ),
    )
    monkeypatch.setattr(matched, "clip", lambda *_: None)
    pcm = struct.pack("ff", 0.0, -0.0)
    monkeypatch.setattr(matched.subprocess, "check_output", lambda *a, **k: pcm)
    parts = [{"type": "input_image", "image_url": "one"}]
    monkeypatch.setattr(
        matched,
        "sample",
        lambda p, d: (
            parts
            if p.name == "control.mp4"
            else [{"type": "input_image", "image_url": "one"}, {"type": "input_audio"}],
            1,
        ),
    )
    ask = SimpleNamespace(event_key=lambda *_: "sample")
    args = (b, ask, b.path / "part.mp4", 119000, 239000, "read")
    assert matched.shared_events(*args) == Events(events=[])
    assert "119000-239000" in b.meta["matched_clips"]
    parts[0]["image_url"] = "changed"
    with pytest.raises(ValueError, match="images"):
        matched.shared_events(*args)
    pcm = struct.pack("f", 0.00001)
    assert matched.shared_events(b, lambda *_: "fresh", *args[2:]) == "fresh"
