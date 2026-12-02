from collections.abc import AsyncIterator

import pytest
from pydantic import ValidationError

from vbench.adapters.clock import VirtualClock
from vbench.adapters.providers.fake import FakeLLM, FakeStreamingSTT, FakeSTT, FakeTTS
from vbench.application.instrumented import InstrumentedTurn, Providers, SttModeError
from vbench.application.speech import AudioFeed, final_transcript, speak
from vbench.config import BenchConfig
from vbench.domain.corpus import AudioClip, Language


async def test_speak_releases_20ms_chunks_in_real_time_and_marks_end_of_speech() -> None:
    clock = VirtualClock()
    ended_at: list[int] = []
    released_at: list[int] = []
    clip = AudioClip.silence(110)  # five 20 ms chunks and one of 10 ms
    async for chunk in speak(clip, clock, lambda: ended_at.append(clock.now_ns())):
        released_at.append(clock.now_ns())
        assert len(chunk) <= 640
    assert [t // 1_000_000 for t in released_at] == [20, 40, 60, 80, 100, 110]
    assert ended_at == [released_at[-1]]


async def test_speak_with_no_audio_still_ends_speech() -> None:
    ended: list[bool] = []
    chunks = [
        c async for c in speak(AudioClip(b"", 16_000), VirtualClock(), lambda: ended.append(True))
    ]
    assert chunks == []
    assert ended == [True]


async def test_audio_feed_yields_what_was_put_until_ended() -> None:
    feed = AudioFeed()
    feed.put(b"a")
    feed.put(b"b")
    feed.end()
    assert [c async for c in feed] == [b"a", b"b"]


async def _chunks(n: int) -> AsyncIterator[bytes]:
    for _ in range(n):
        yield b"\x00\x00" * 320  # 20 ms at 16 kHz


async def test_fake_streaming_stt_partial_during_speech_final_after() -> None:
    clock = VirtualClock()
    stt = FakeStreamingSTT(clock, first_partial_ms=40, final_ms=200)
    results = [r async for r in stt.transcribe_stream(_chunks(5), 16_000, Language.EN)]
    assert [r.is_final for r in results] == [False, True]
    assert clock.now_ns() == 200_000_000  # only the endpointing delay costs fake time


async def test_fake_streaming_stt_short_audio_still_gives_a_partial() -> None:
    stt = FakeStreamingSTT(VirtualClock(), first_partial_ms=500)
    results = [r async for r in stt.transcribe_stream(_chunks(2), 16_000, Language.AR)]
    assert [r.is_final for r in results] == [False, True]


@pytest.mark.parametrize("streaming", [False, True])
async def test_final_transcript_reads_both_stt_kinds(streaming: bool) -> None:
    clock = VirtualClock()
    stt = FakeStreamingSTT(clock) if streaming else FakeSTT(clock)
    text = await final_transcript(stt, AudioClip.silence(100), Language.EN)
    assert text == "what is the weather like today"


def test_streaming_mode_needs_fake_providers() -> None:
    assert BenchConfig.model_validate({"stt_mode": "streaming"}).stt_mode == "streaming"
    with pytest.raises(ValidationError, match="streaming"):
        BenchConfig.model_validate({"stt_mode": "streaming", "providers": {"kind": "openai"}})


def test_a_turn_refuses_the_wrong_stt_mode() -> None:
    clock = VirtualClock()
    llm, tts = FakeLLM(clock), FakeTTS(clock)
    batch = InstrumentedTurn.begin(Providers(FakeSTT(clock), llm, tts), clock)
    streaming = InstrumentedTurn.open(Providers(FakeStreamingSTT(clock), llm, tts), clock)
    assert batch.stt.name == "fake-stt"
    assert streaming.streaming_stt.name == "fake-streaming-stt"
    with pytest.raises(SttModeError):
        _ = batch.streaming_stt
    with pytest.raises(SttModeError):
        _ = streaming.stt
