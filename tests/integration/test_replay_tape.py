"""Every harness sends the request the committed tape answers, and gets its stream back.

The tape in `examples/tapes/` is in Tape's file format. Here a mock transport serves it the
way the proxy does in replay mode: it matches the JSON request body and writes the recorded
chunks. The test against the real proxy is in `test_replay_proxy.py`.
"""

import json
from pathlib import Path
from typing import Any, cast

import httpx2 as httpx
import pytest
from openai import AsyncOpenAI

from vbench.adapters.clock import MonotonicClock
from vbench.adapters.harnesses.registry import harness_factory
from vbench.adapters.providers.fake import FakeSTT, FakeTTS
from vbench.adapters.providers.openai_compat import OpenAILLM
from vbench.application.instrumented import Providers, turn_messages
from vbench.config import BenchConfig, ReplayProviders
from vbench.domain.corpus import AudioClip, Language, Utterance

ROOT = Path(__file__).parents[2]
TAPES = ROOT / "examples" / "tapes"
UTTERANCE = Utterance("en-00", Language.EN, "", AudioClip.silence(300))


def _tape() -> dict[str, Any]:
    (path,) = TAPES.glob("*.json")
    return cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))


def _reply(tape: dict[str, Any]) -> str:
    text = ""
    for chunk in tape["response"]["chunks"]:
        payload = chunk["data"].removeprefix("data: ").strip()
        if payload != "[DONE]":
            text += json.loads(payload)["choices"][0]["delta"].get("content") or ""
    return text


class _TapeTransport:
    """Answers a request whose JSON body equals the tape's, as replay mode does."""

    def __init__(self, tape: dict[str, Any]) -> None:
        self.tape = tape
        self.bodies: list[dict[str, Any]] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        body = cast(dict[str, Any], json.loads(request.content))
        self.bodies.append(body)
        recorded = self.tape["request"]
        if request.url.path != recorded["path"] or body != recorded["body"]:
            return httpx.Response(404, json={"error": {"message": "no tape matches"}})
        content = "".join(c["data"] for c in self.tape["response"]["chunks"]).encode()
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, content=content)


def _config() -> BenchConfig:
    return BenchConfig.load(ROOT / "examples" / "replay.yaml")


def test_example_config_points_the_llm_at_the_proxy() -> None:
    providers = _config().providers
    assert isinstance(providers, ReplayProviders)
    assert str(providers.llm_base_url) == "http://127.0.0.1:8787/v1"


def test_tape_holds_a_streamed_chat_completion() -> None:
    tape = _tape()
    assert tape["version"] == 1
    assert tape["request"]["body"]["stream"] is True
    assert tape["response"]["chunks"][-1]["data"] == "data: [DONE]\n\n"
    assert _reply(tape).endswith(".")


@pytest.mark.parametrize("harness", ["raw", "pipecat", "livekit"])
async def test_every_harness_replays_the_tape(harness: str) -> None:
    pytest.importorskip(
        {"raw": "vbench", "pipecat": "pipecat", "livekit": "livekit.agents"}[harness]
    )
    tape = _tape()
    transport = _TapeTransport(tape)
    replay = _config().providers
    assert isinstance(replay, ReplayProviders)
    client = AsyncOpenAI(
        api_key="unused",
        base_url=str(replay.llm_base_url),
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(transport)),
    )
    clock = MonotonicClock()
    llm = OpenAILLM(client, replay.llm_model)
    providers = Providers(stt=FakeSTT(clock), llm=llm, tts=FakeTTS(clock))
    pipeline = harness_factory(harness, providers, clock)()
    try:
        timings = [await pipeline.run(UTTERANCE) for _ in range(2)]
    finally:
        await pipeline.aclose()

    assert transport.bodies == [tape["request"]["body"]] * 2
    for t in timings:
        assert t.llm_request_ms <= t.llm_first_token_ms <= t.first_audio_ms


async def test_reply_text_comes_from_the_tape() -> None:
    tape = _tape()
    client = AsyncOpenAI(
        api_key="unused",
        base_url="http://127.0.0.1:8787/v1",
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(_TapeTransport(tape))),
    )
    llm = OpenAILLM(client, tape["request"]["body"]["model"])
    deltas = [d async for d in llm.stream(turn_messages(FakeSTT(MonotonicClock()).fixed_text))]
    assert "".join(deltas) == _reply(tape)
