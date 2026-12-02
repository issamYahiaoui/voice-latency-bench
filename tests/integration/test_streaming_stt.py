"""Streaming STT through every harness: audio fed in 20 ms real-time chunks.

Every timing is from end of speech, so `stt_final` is the STT's endpointing latency
whatever the utterance length, and the partial heard mid-utterance is negative.
"""

import asyncio
from collections.abc import Callable

import pytest

from vbench.adapters.clock import MonotonicClock, VirtualClock
from vbench.adapters.harnesses.raw import RawPipeline
from vbench.adapters.providers.fake import FakeLLM, FakeStreamingSTT, FakeTTS
from vbench.application.instrumented import Providers
from vbench.application.ports import Clock, VoicePipeline
from vbench.domain.corpus import AudioClip, Language, Utterance
from vbench.domain.timings import TurnTimings

FIRST_PARTIAL_MS = 100
STT_FINAL_MS = 200
TIMEOUT_S = 60

SHORT = Utterance("en-short", Language.EN, "", AudioClip.silence(400))
LONG = Utterance("ar-long", Language.AR, "", AudioClip.silence(1200))

Factory = Callable[[Providers, Clock], VoicePipeline]


def _raw(providers: Providers, clock: Clock) -> VoicePipeline:
    return RawPipeline(providers, clock)


def _pipecat(providers: Providers, clock: Clock) -> VoicePipeline:
    pytest.importorskip("pipecat")
    from vbench.adapters.harnesses.pipecat import PipecatPipeline

    return PipecatPipeline(providers=providers, clock=clock)


def _livekit(providers: Providers, clock: Clock) -> VoicePipeline:
    pytest.importorskip("livekit.agents")
    from vbench.adapters.harnesses.livekit import LiveKitPipeline

    return LiveKitPipeline(providers=providers, clock=clock)


HARNESSES = [
    pytest.param(_raw, id="raw"),
    pytest.param(_pipecat, id="pipecat"),
    pytest.param(_livekit, id="livekit"),
]


def _providers(clock: Clock) -> Providers:
    return Providers(
        stt=FakeStreamingSTT(clock, first_partial_ms=FIRST_PARTIAL_MS, final_ms=STT_FINAL_MS),
        llm=FakeLLM(clock),
        tts=FakeTTS(clock),
    )


async def _run(factory: Factory, clock: Clock, utterances: list[Utterance]) -> list[TurnTimings]:
    pipeline = factory(_providers(clock), clock)
    try:
        async with asyncio.timeout(TIMEOUT_S):
            return [await pipeline.run(u) for u in utterances]
    finally:
        async with asyncio.timeout(TIMEOUT_S):
            await pipeline.aclose()


@pytest.mark.parametrize("factory", HARNESSES)
async def test_virtual_stt_final_is_measured_from_end_of_speech(factory: Factory) -> None:
    short, long = await _run(factory, VirtualClock(), [SHORT, LONG])
    for t, clip in ((short, SHORT.audio), (long, LONG.audio)):
        # The fake answers `final_ms` after the audio ends, whatever its length.
        assert t.stt_final_ms == STT_FINAL_MS
        # The partial was heard `first_partial_ms` into speech, before it ended. A
        # framework's queues reach the STT a few event-loop hops after the frame is
        # handed over, and under VirtualClock each hop lets the speaker release another
        # 20 ms chunk, so only raw hears it at exactly that point.
        heard_at = FIRST_PARTIAL_MS - clip.duration_ms
        assert heard_at <= t.stt_first_partial_ms < 0
        if factory is _raw:
            assert t.stt_first_partial_ms == pytest.approx(heard_at)
        assert t.stt_final_ms <= t.llm_request_ms <= t.llm_first_token_ms <= t.first_audio_ms


@pytest.mark.parametrize("factory", HARNESSES)
async def test_virtual_streaming_runs_repeat_exactly(factory: Factory) -> None:
    first = await _run(factory, VirtualClock(), [SHORT, LONG, SHORT])
    second = await _run(factory, VirtualClock(), [SHORT, LONG, SHORT])
    assert first == second


@pytest.mark.parametrize("factory", HARNESSES)
async def test_monotonic_audio_is_paced_in_real_time(factory: Factory) -> None:
    clock = MonotonicClock()
    started = clock.now_ns()
    (t,) = await _run(factory, clock, [LONG])
    elapsed_ms = (clock.now_ns() - started) / 1_000_000
    # The turn cannot end before the user has finished speaking and the reply has begun.
    assert elapsed_ms >= LONG.audio.duration_ms + t.first_audio_ms
    # Final from end of speech: the fake's delay plus harness time, far below the
    # 1.2 s utterance it would include if it were measured from the start of speech.
    assert STT_FINAL_MS <= t.stt_final_ms < STT_FINAL_MS + 400
    assert t.stt_first_partial_ms < 0
