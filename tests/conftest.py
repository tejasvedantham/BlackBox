"""Tests may use explicit fixture credentials only."""

import pytest


@pytest.fixture(autouse=True)
def isolate_credentials(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("BLACKBOX_OFFLINE", raising=False)
    monkeypatch.delenv("BLACKBOX_ALLOW_LIVE", raising=False)
    monkeypatch.setattr("blackbox.credentials.LOCAL", tmp_path / "unused-test-key")
