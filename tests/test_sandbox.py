from blackbox.build import fixture, check
from blackbox.sandbox import Sandbox, validate
import pytest


def test_bad_name():
    with pytest.raises(ValueError):
        validate({"../service.py": "x", "test_service.py": "x"})


def test_container(tmp_path):
    path = tmp_path / "private-sentinel"
    path.write_text("never mounted")
    files = fixture()
    files["test_service.py"] += f"""
def test_isolation():
 import os, socket
 assert os.getuid()!=0
 assert not os.path.exists({str(path)!r})
 assert not os.getenv("OPENAI_API_KEY")
 assert not os.path.exists('/var/run/docker.sock')
 assert not open("/proc/net/route").read().splitlines()[1:]
 assert socket.socket().connect_ex(("192.0.2.1",80))!=0
"""
    assert check(files, [])["paths"]
    with Sandbox(files) as other:
        assert other.call("snapshot")["orders"] == []
