import json

import pytest

from evaluation import narration


def test_matched_pair(tmp_path, monkeypatch):
    paths = []
    for side in ["silent", "narrated"]:
        arms = {"A": {"id": "shared"}}
        for arm in "BC":
            uid = side + arm
            folder = tmp_path / uid
            folder.mkdir()
            (folder / "source-0.mp4").touch()
            arms[arm] = dict(
                id=uid,
                passed=65 if side == "silent" else 66,
                first_divergences={"x": {}} if side == "silent" else {},
            )
        path = tmp_path / (side + ".json")
        path.write_text(json.dumps(dict(provider="live", denominator=150, arms=arms)))
        paths.append(path)
    monkeypatch.setattr(
        narration,
        "frozen",
        lambda *_: (
            {},
            dict(
                model="fake",
                limits={},
                lock="x",
                prompt_version="1",
                inputs={narration.digest(b""): {}},
            ),
        ),
    )
    monkeypatch.setattr(narration, "video_digest", lambda x: "matching")
    monkeypatch.setattr(
        narration, "has_audio", lambda path: path.parent.name.startswith("narrated")
    )
    result = narration.compare(*paths, root=tmp_path)
    assert result["B"]["delta"] == 1 and result["C"]["gains"] == ["x"]
    monkeypatch.setattr(narration, "video_digest", lambda x: x.parent.name)
    with pytest.raises(ValueError, match="Visual streams"):
        narration.compare(*paths, root=tmp_path)


def test_sampled_pair_uses_matching_frames_and_clip_times(tmp_path, monkeypatch):
    from blackbox.evidence import windows

    assert list(windows(240000)) == [(0, 120000), (119000, 239000), (238000, 240000)]
    a, b = tmp_path / "silent.mp4", tmp_path / "spoken.mp4"
    monkeypatch.setattr(narration, "media", lambda path: {"duration": 2000})
    monkeypatch.setattr(narration, "video_digest", lambda path: b"same")
    monkeypatch.setattr(narration, "has_audio", lambda path: path == b)
    frame = dict(type="input_image", image_url="same")
    speech = dict(type="input_audio", audio_url="data:audio/mp4;base64,QQ==")
    parts = {a: [frame], b: [frame, speech]}
    monkeypatch.setattr(narration, "sample", lambda path, _: (parts[path], 0))
    assert [c["frames"] for c in narration.preflight(a, b)] == [1, 1]
    parts[b] = [frame]
    with pytest.raises(ValueError, match="audio"):
        narration.preflight(a, b)
    parts[b] = [dict(frame, image_url="different"), speech]
    with pytest.raises(ValueError, match="frames"):
        narration.preflight(a, b)
