"""Deepgram STT and Cartesia TTS against a mock HTTP server speaking their wire formats."""

import io
import json
import wave
from collections.abc import AsyncIterator, Callable

import httpx
import pytest

from vbench.adapters.providers.cartesia import CARTESIA_VERSION, CartesiaTTS, cartesia_client
from vbench.adapters.providers.deepgram import DeepgramSTT, deepgram_client
from vbench.domain.corpus import Language

Handler = Callable[[httpx.Request], httpx.Response]


def _mocked(client: httpx.AsyncClient, handler: Handler) -> httpx.AsyncClient:
    """The real client's base URL and headers, with requests answered by `handler`."""
    return httpx.AsyncClient(
        base_url=client.base_url, headers=client.headers, transport=httpx.MockTransport(handler)
    )


def _listen_response(transcript: str) -> dict[str, object]:
    return {
        "metadata": {"request_id": "r", "duration": 0.02, "channels": 1},
        "results": {
            "channels": [
                {"alternatives": [{"transcript": transcript, "confidence": 0.98, "words": []}]}
            ]
        },
    }


async def test_deepgram_posts_wav_and_yields_one_final() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=_listen_response("مرحبا بكم"))

    client = _mocked(deepgram_client("dg-key", "https://dg.test"), handler)
    stt = DeepgramSTT(client, "nova-3")
    got = [t async for t in stt.transcribe(b"\x01\x00" * 160, 16_000, Language.AR)]

    assert [(t.text, t.is_final) for t in got] == [("مرحبا بكم", True)]
    request = seen[0]
    assert request.method == "POST"
    assert request.url.path == "/v1/listen"
    assert request.url.params["model"] == "nova-3"
    assert request.url.params["language"] == "ar"
    assert request.headers["authorization"] == "Token dg-key"
    assert request.headers["content-type"] == "audio/wav"
    with wave.open(io.BytesIO(request.content)) as wav:
        assert (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) == (16_000, 1, 2)
        assert wav.readframes(160) == b"\x01\x00" * 160


async def test_deepgram_empty_result_is_an_empty_final() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"metadata": {}, "results": {"channels": []}})

    stt = DeepgramSTT(_mocked(deepgram_client("k", "https://dg.test"), handler), "nova-3")
    got = [t async for t in stt.transcribe(b"\x00\x00" * 160, 16_000, Language.EN)]
    assert [(t.text, t.is_final) for t in got] == [("", True)]


async def test_deepgram_error_status_raises() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"err_code": "INVALID_AUTH"})

    stt = DeepgramSTT(_mocked(deepgram_client("bad", "https://dg.test"), handler), "nova-3")
    with pytest.raises(httpx.HTTPStatusError):
        _ = [t async for t in stt.transcribe(b"\x00\x00" * 160, 16_000, Language.EN)]


async def _stream(chunks: list[bytes]) -> AsyncIterator[bytes]:
    for chunk in chunks:
        yield chunk


async def test_cartesia_requests_raw_pcm_and_streams_chunks() -> None:
    seen: list[httpx.Request] = []
    chunks = [b"\x01\x00" * 240, b"\x02\x00" * 240, b"\x03\x00" * 240]

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, content=_stream(chunks))

    client = _mocked(cartesia_client("ct-key", "https://ct.test"), handler)
    tts = CartesiaTTS(client, "sonic-3.5", "voice-1")
    audio = b"".join([c async for c in tts.synthesize("مرحبا", Language.AR)])

    assert audio == b"".join(chunks)
    assert tts.sample_rate == 24_000
    request = seen[0]
    assert request.url.path == "/tts/bytes"
    assert request.headers["authorization"] == "Bearer ct-key"
    assert request.headers["cartesia-version"] == CARTESIA_VERSION
    assert json.loads(request.content) == {
        "model_id": "sonic-3.5",
        "transcript": "مرحبا",
        "voice": {"id": "voice-1"},
        "language": "ar",
        "output_format": {"container": "raw", "encoding": "pcm_s16le", "sample_rate": 24_000},
    }


async def test_cartesia_error_status_raises() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"error": "voice not found"})

    tts = CartesiaTTS(_mocked(cartesia_client("k", "https://ct.test"), handler), "sonic-3.5", "x")
    with pytest.raises(httpx.HTTPStatusError):
        _ = [c async for c in tts.synthesize("hi", Language.EN)]
