"""Verify SDK serialization against a network-free transport, always with a dummy key."""

import json

import httpx
from blackbox.evidence import Events
from blackbox.protocol import Limits, Run
from blackbox.provider import Astra
from openai import OpenAI
from test_evidence import video


def test_sdk_contract(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "offline-transport")
    run = Run("B", True, Limits(cents=2500), tmp_path)
    path = video(run.path)
    actions = []

    def handle(req):
        assert req.url.host == "localhost"
        actions.append((req.method, req.url.path))
        if req.method == "DELETE":
            return httpx.Response(200, json={"id": "file-test", "object": "file", "deleted": True})
        if req.url.path == "/v1/files":
            assert b"user_data" in req.content
            return httpx.Response(
                200,
                json={
                    "id": "file-test",
                    "object": "file",
                    "purpose": "user_data",
                    "bytes": 12,
                    "filename": "test.mp4",
                    "created_at": 1,
                    "status": "processed",
                },
            )
        body = json.loads(req.content)
        assert "JSON" in body["input"][0]["content"][-1]["text"]
        assert body["tools"] == [{"type": "video_read", "execution": "server"}]
        assert body["store"] is False
        assert body["input"][0]["content"][0] == {
            "type": "input_video_reference",
            "execution": "server",
            "file_id": "file-test",
        }
        return httpx.Response(
            200,
            json={
                "id": "resp_test",
                "created_at": 1,
                "object": "response",
                "model": "gpt-6.3-astra",
                "status": "completed",
                "output": [
                    {"type": "video_read_call", "id": "v1", "status": "completed"},
                    {
                        "id": "msg_1",
                        "type": "message",
                        "role": "assistant",
                        "status": "completed",
                        "content": [
                            {"type": "output_text", "text": '{"events":[]}', "annotations": []}
                        ],
                    },
                ],
                "usage": {"input_tokens": 5, "output_tokens": 8, "total_tokens": 13},
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handle)) as http:
        client = OpenAI(
            api_key="dummy", base_url="http://localhost/v1", max_retries=0, http_client=http
        )
        assert Astra(run, client)(Events, "read sample", path).events == []
    assert actions == [
        ("POST", "/v1/files"),
        ("POST", "/v1/responses"),
        ("DELETE", "/v1/files/file-test"),
    ]


def test_bounded_frames(tmp_path):
    from blackbox.evidence import media
    from blackbox.sampling import sample

    path = video(tmp_path)
    parts, bound = sample(path, media(path)["duration"])
    frames = [part for part in parts if part["type"] == "input_image"]
    assert 0 < len(frames) <= 64
    assert frames[0]["image_url"].startswith("data:image/jpeg;base64,")
    assert bound >= 2500 * len(frames)


def test_credit_rejection_pauses_run(tmp_path, monkeypatch):
    import pytest
    from blackbox import pipeline
    from blackbox.budget import summary
    from blackbox.provider import CreditExhausted

    monkeypatch.setenv("OPENAI_API_KEY", "offline-transport")
    run = Run("A", True, Limits(cents=2000), tmp_path)

    def deny(req):
        return httpx.Response(
            429, json={"error": {"code": "credit_balance_exhausted", "message": "No credit"}}
        )

    with httpx.Client(transport=httpx.MockTransport(deny)) as http:
        client = OpenAI(
            api_key="dummy", base_url="http://localhost/v1", max_retries=0, http_client=http
        )
        monkeypatch.setattr(pipeline, "Astra", lambda run: Astra(run, client))
        with pytest.raises(CreditExhausted):
            pipeline.pipeline(run, [])
    assert run.meta["state"] == "credit-exhausted"
    assert run.meta["waiting_since"] and not run.meta["reserved"]
    assert summary(tmp_path)["available_cents"] == 2000


def test_text_only_preflight_keeps_global_limit(tmp_path, monkeypatch):
    from types import SimpleNamespace as NS

    from blackbox.budget import Ledger, summary

    monkeypatch.setenv("OPENAI_API_KEY", "offline-transport")
    run = Run("A", True, Limits(cents=2000), tmp_path)
    run.configure_experiment(sampled=True, extended=True)
    Ledger(tmp_path, "previous", 2000).hold(1920)
    inputs = []

    def count(**kw):
        inputs.append(kw["input"])
        return NS(input_tokens=9000)

    def generate(**kw):
        assert inputs == [kw["input"]]
        assert kw["max_output_tokens"] == 15000
        assert 0 <= summary(tmp_path)["available_cents"] <= 11
        return NS(
            status="completed",
            usage=NS(input_tokens=9000, output_tokens=10),
            output_text='{"events":[]}',
        )

    client = NS(responses=NS(input_tokens=NS(count=count), create=generate))
    assert Astra(run, client)(Events, "abc" * 15000).events == []
    assert summary(tmp_path)["available_cents"] == 72
