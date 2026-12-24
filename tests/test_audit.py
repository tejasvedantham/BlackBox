import zipfile
from io import BytesIO

import pytest

from infrastructure.audit import inspect_archive


@pytest.mark.parametrize(
    "name,body",
    [
        ("service.py", "fake-secret"),
        ("private/file", "hello"),
        ("video.mp4", "x"),
        ("../hello", "hello"),
    ],
)
def test_export_rejected(name, body):
    with zipfile.ZipFile(BytesIO(), "w") as z:
        z.writestr(name, body)
        with pytest.raises(ValueError):
            inspect_archive(z, b"fake-secret")
