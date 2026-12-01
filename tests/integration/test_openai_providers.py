"""OpenAI-compatible adapters against a mock HTTP server speaking the wire format."""

import json

import httpx2 as httpx
from openai import AsyncOpenAI

from vbench.adapters.providers.openai_compat import OpenAILLM, OpenAISTT, OpenAITTS
from vbench.application.ports import ChatMessage
from vbench.domain.corpus import Language


def _sse(events: list[dict[str, object]]) -> bytes:
    body = "".join(f"data: {json.dumps(e)}\n\n" for e in events) + "data: [DONE]\n\n"
    return body.encode()


def _handler(request: httpx.Request) -> httpx.Response:
    sse = {"content-type": "text/event-stream"}
    if request.url.path.endswith("/audio/transcriptions"):
        assert b'name="language"' in request.content
        events: list[dict[str, object]] = [
            {"type": "transcript.text.delta", "delta": "مرحبا"},
            {"type": "transcript.text.delta", "delta": " بكم"},
            {"type": "transcript.text.done", "text": "مرحبا بكم"},
        ]
        return httpx.Response(200, headers=sse, content=_sse(events))
    if request.url.path.endswith("/chat/completions"):
        body = json.loads(request.content)
        assert body["stream"] is True
        assert body["messages"][0]["role"] == "system"
        chunks: list[dict[str, object]] = [
            {
                "id": "c",
                "object": "chat.completion.chunk",
                "created": 0,
                "model": "m",
                "choices": [{"index": 0, "delta": {"content": word}, "finish_reason": None}],
            }
            for word in ("Hello", " there.")
        ]
        return httpx.Response(200, headers=sse, content=_sse(chunks))
    if request.url.path.endswith("/audio/speech"):
        assert json.loads(request.content)["response_format"] == "pcm"
        return httpx.Response(200, content=b"\x01\x00" * 480)
    return httpx.Response(404)


def _client() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key="test",
        base_url="https://gateway.test/v1",
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(_handler)),
    )


async def test_stt_streams_partials_then_final() -> None:
    stt = OpenAISTT(_client(), "gpt-transcribe")
    got = [t async for t in stt.transcribe(b"\x00\x00" * 160, 16_000, Language.AR)]
    assert [t.is_final for t in got] == [False, False, True]
    assert got[-1].text == "مرحبا بكم"


async def test_llm_streams_deltas() -> None:
    llm = OpenAILLM(_client(), "m")
    messages = [ChatMessage("system", "s"), ChatMessage("user", "hi")]
    assert [d async for d in llm.stream(messages)] == ["Hello", " there."]


async def test_tts_streams_pcm() -> None:
    tts = OpenAITTS(_client(), "gpt-4o-mini-tts", "alloy")
    audio = b"".join([c async for c in tts.synthesize("hi", Language.EN)])
    assert len(audio) == 960
    assert tts.sample_rate == 24_000
