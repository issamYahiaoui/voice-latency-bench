"""Barge-in through every harness: the user talks over the reply and the audio must stop.

`stop_audio` is when the harness stopped handing the reply's audio to its output, so the
time to stop is `stop_audio - barge_in`. Each reply here holds two seconds of audio, so a
reply that was not cut short would be easy to see.
"""

import asyncio
from collections.abc import AsyncIterator, Callable

import pytest

from vbench.adapters.clock import MonotonicClock, VirtualClock
from vbench.adapters.harnesses.registry import harness_factory
from vbench.adapters.providers.fake import FakeLLM, FakeStreamingSTT, FakeSTT, FakeTTS
from vbench.application.barge_in import ReplyEndedError
from vbench.application.instrumented import Providers
from vbench.application.ports import Clock, VoicePipeline
from vbench.domain.corpus import AudioClip, Language, Utterance
from vbench.domain.timings import TurnTimings

AFTER_MS = 100
CHUNKS_PER_SENTENCE = 50  # one second of audio per sentence; the reply has two
TIMEOUT_S = 60

UTTERANCES = [
    Utterance("en-00", Language.EN, "", AudioClip.silence(300)),
    Utterance("ar-00", Language.AR, "", AudioClip.silence(400)),
    Utterance("en-01", Language.EN, "", AudioClip.silence(300)),
]


class CountingTTS:
    """FakeTTS that counts the chunks it produced, across every turn."""

    def __init__(self, inner: FakeTTS) -> None:
        self.inner = inner
        self.name = inner.name
        self.sample_rate = inner.sample_rate
        self.chunks = 0

    async def synthesize(self, text: str, language: Language) -> AsyncIterator[bytes]:
        async for chunk in self.inner.synthesize(text, language):
            self.chunks += 1
            yield chunk


def _harness(name: str) -> str:
    if name != "raw":
        pytest.importorskip({"pipecat": "pipecat", "livekit": "livekit.agents"}[name])
    return name


HARNESSES = [pytest.param(n, id=n) for n in ("raw", "pipecat", "livekit")]
STT_MODES = [pytest.param(False, id="batch"), pytest.param(True, id="streaming")]


def _providers(clock: Clock, streaming: bool, tts: CountingTTS | FakeTTS) -> Providers:
    stt = FakeStreamingSTT(clock) if streaming else FakeSTT(clock)
    return Providers(stt=stt, llm=FakeLLM(clock), tts=tts)


async def _run(
    build: Callable[[], VoicePipeline], utterances: list[Utterance]
) -> list[TurnTimings]:
    pipeline = build()
    try:
        async with asyncio.timeout(TIMEOUT_S):
            return [await pipeline.run(u) for u in utterances]
    finally:
        async with asyncio.timeout(TIMEOUT_S):
            await pipeline.aclose()


@pytest.mark.parametrize("streaming", STT_MODES)
@pytest.mark.parametrize("name", HARNESSES)
async def test_barge_in_stops_the_reply(name: str, streaming: bool) -> None:
    clock = MonotonicClock()
    tts = CountingTTS(FakeTTS(clock, chunks=CHUNKS_PER_SENTENCE))
    build = harness_factory(_harness(name), _providers(clock, streaming, tts), clock, AFTER_MS)
    turns = await _run(build, UTTERANCES)
    for t in turns:
        assert t.barge_in_ms >= t.first_audio_ms + AFTER_MS
        assert 0 <= t.stop_ms < 50
    # Two full replies per turn would be 100 chunks each: every reply was cut short.
    assert tts.chunks < len(turns) * CHUNKS_PER_SENTENCE


@pytest.mark.parametrize("name", HARNESSES)
async def test_barge_in_repeats_exactly_on_the_virtual_clock(name: str) -> None:
    runs: list[list[TurnTimings]] = []
    for _ in range(2):
        clock = VirtualClock()
        providers = _providers(clock, False, FakeTTS(clock))
        runs.append(await _run(harness_factory(_harness(name), providers, clock), UTTERANCES))
    assert runs[0] == runs[1]
    assert all(t.stop_ms >= 0 for t in runs[0])


@pytest.mark.parametrize("name", HARNESSES)
async def test_a_reply_that_ends_before_the_barge_in_is_an_error(name: str) -> None:
    clock = MonotonicClock()
    providers = Providers(
        stt=FakeSTT(clock, first_partial_ms=0, final_ms=0),
        llm=FakeLLM(clock, first_token_ms=0, token_interval_ms=0),
        tts=FakeTTS(clock, first_byte_ms=0, chunk_interval_ms=0, chunks=1),
    )
    build = harness_factory(_harness(name), providers, clock, barge_in_after_ms=5_000)
    with pytest.raises(ReplyEndedError):
        await _run(build, UTTERANCES[:1])
