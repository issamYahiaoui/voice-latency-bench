"""The Deepgram, OpenAI-compatible and Cartesia combination wired through every harness.

All three providers answer from mock HTTP servers, so this runs without keys and checks
that a real-provider turn produces ordered timings in each harness.
"""

import asyncio
import json
from collections.abc import AsyncIterator

import httpx
import httpx2
import pytest
from openai import AsyncOpenAI

from vbench.adapters.clock import MonotonicClock
from vbench.adapters.harnesses.registry import harness_factory
from vbench.adapters.providers.cartesia import CartesiaTTS, cartesia_client
from vbench.adapters.providers.deepgram import DeepgramSTT, deepgram_client
from vbench.adapters.providers.openai_compat import OpenAILLM
from vbench.application.instrumented import Providers
from vbench.bootstrap import MissingCredentialsError, build_providers
from vbench.config import BenchConfig, DeepgramCartesiaProviders, Settings
from vbench.domain.corpus import AudioClip, Language, Utterance

UTTERANCE = Utterance("en-00", Language.EN, "what is the weather", AudioClip.silence(500))


def _deepgram(request: httpx.Request) -> httpx.Response:
    alternative = {"transcript": "what is the weather"}
    return httpx.Response(200, json={"results": {"channels": [{"alternatives": [alternative]}]}})


async def _audio() -> AsyncIterator[bytes]:
    for _ in range(20):  # 20 x 20 ms of 24 kHz audio, paced so the reply outlasts the barge-in
        await asyncio.sleep(0.02)
        yield b"\x01\x00" * 480


def _cartesia(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, content=_audio())


def _chat(request: httpx2.Request) -> httpx2.Response:
    chunks = [
        {
            "id": "c",
            "object": "chat.completion.chunk",
            "created": 0,
            "model": "m",
            "choices": [{"index": 0, "delta": {"content": word}, "finish_reason": None}],
        }
        for word in ("It is", " sunny.", " Warm", " too.")
    ]
    body = "".join(f"data: {json.dumps(c)}\n\n" for c in chunks) + "data: [DONE]\n\n"
    return httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=body)


def _providers() -> Providers:
    dg = deepgram_client("k", "https://dg.test")
    ct = cartesia_client("k", "https://ct.test")
    llm_client = AsyncOpenAI(
        api_key="k",
        base_url="https://llm.test/v1",
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(_chat)),
    )
    return Providers(
        stt=DeepgramSTT(
            httpx.AsyncClient(
                base_url=dg.base_url, headers=dg.headers, transport=httpx.MockTransport(_deepgram)
            ),
            "nova-3",
        ),
        llm=OpenAILLM(llm_client, "m"),
        tts=CartesiaTTS(
            httpx.AsyncClient(
                base_url=ct.base_url, headers=ct.headers, transport=httpx.MockTransport(_cartesia)
            ),
            "sonic-3.5",
            "voice-1",
        ),
    )


@pytest.mark.parametrize("harness", ["raw", "pipecat", "livekit"])
async def test_one_turn_through_each_harness(harness: str) -> None:
    clock = MonotonicClock()
    pipeline = harness_factory(harness, _providers(), clock, barge_in_after_ms=50)()
    try:
        t = await pipeline.run(UTTERANCE)
    finally:
        await pipeline.aclose()
    # The REST endpoint sends no partials: both marks come from the one final transcript.
    assert 0 <= t.stt_final_ms - t.stt_first_partial_ms < 1
    assert t.stt_final_ms <= t.llm_request_ms <= t.llm_first_token_ms
    assert t.llm_first_token_ms <= t.tts_request_ms <= t.tts_first_byte_ms <= t.first_audio_ms


def _config(**provider: str) -> BenchConfig:
    return BenchConfig.model_validate({"providers": {"kind": "deepgram-cartesia", **provider}})


def _settings(**values: str) -> Settings:
    keys = {
        "openai_api_key": "o",
        "deepgram_api_key": "d",
        "cartesia_api_key": "c",
        "cartesia_voice_id": "env-voice",
    }
    return Settings.model_validate({**keys, **values})


def test_config_builds_the_combination() -> None:
    providers = build_providers(_config(), _settings(), MonotonicClock())
    assert (providers.stt.name, providers.llm.name, providers.tts.name) == (
        "deepgram-stt",
        "openai-llm",
        "cartesia-tts",
    )
    assert isinstance(providers.tts, CartesiaTTS)
    assert providers.tts.voice_id == "env-voice"
    assert isinstance(_config().providers, DeepgramCartesiaProviders)


def test_voice_in_config_wins_over_environment() -> None:
    providers = build_providers(_config(tts_voice_id="cfg-voice"), _settings(), MonotonicClock())
    assert isinstance(providers.tts, CartesiaTTS)
    assert providers.tts.voice_id == "cfg-voice"


@pytest.mark.parametrize(
    ("missing", "variable"),
    [
        ("deepgram_api_key", "VBENCH_DEEPGRAM_API_KEY"),
        ("cartesia_api_key", "VBENCH_CARTESIA_API_KEY"),
        ("openai_api_key", "VBENCH_OPENAI_API_KEY"),
        ("cartesia_voice_id", "VBENCH_CARTESIA_VOICE_ID"),
    ],
)
def test_missing_key_names_the_variable(missing: str, variable: str) -> None:
    settings = _settings().model_copy(update={missing: None})
    with pytest.raises(MissingCredentialsError, match=variable):
        build_providers(_config(), settings, MonotonicClock())
