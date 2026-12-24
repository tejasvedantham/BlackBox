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
        lambda *_: ({}, dict(model="fake", limits={}, lock="x", prompt_version="1")),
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
