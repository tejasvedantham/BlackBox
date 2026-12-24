import pytest
from blackbox.protocol import digest

from evaluation.score import verify_pair


def test_verified_pair_allows_only_serialization_differences():
    original = b'{"id":"1","after":{"tax":1,"rate":2}}\n{"id":"2"}\n'
    serialized = b'{"after":{"rate":2,"tax":1},"id":"1"}\n{"id":"2"}\n'
    verify_pair(serialized, original, digest(original))
    for changed in [
        serialized.replace(b":1", b":true"),
        serialized.replace(b":2", b":3"),
        b"\n".join(reversed(serialized.splitlines())),
    ]:
        with pytest.raises(ValueError, match="observations"):
            verify_pair(changed, original, digest(original))
    with pytest.raises(ValueError, match="digest"):
        verify_pair(original, serialized, digest(original))
