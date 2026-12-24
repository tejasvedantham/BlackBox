import json

import pytest

from evaluation.aggregate import aggregate


def test_repeats(tmp_path):
    paths = []
    for i, values in enumerate([[10, 20, 30], [15, 14, 17], [3, 5, 10]]):
        path = tmp_path / str(i)
        path.write_text(
            json.dumps(
                {
                    "provider": "local",
                    "denominator": 40,
                    "arms": {k: {"id": k + str(i), "passed": v} for k, v in zip("ABC", values)},
                }
            )
        )
        paths.append(path)
    result = aggregate(paths)
    assert result["scores"]["C"]["median"] == 17
    assert result["deltas"]["B-A"]["minimum"] == -1
    with pytest.raises(ValueError):
        aggregate([paths[0], paths[0]])
