import asyncio
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass, field

import pytest

from vbench.adapters.clock import MonotonicClock, VirtualClock
from vbench.adapters.providers.fake import FakeLLM, FakeSTT, FakeTTS
from vbench.application.instrumented import Providers, turn_messages
from vbench.application.ports import ChatMessage, Clock, Transcript
from vbench.domain.corpus import AudioClip, Language, Utterance
from vbench.domain.timings import TurnTimings

# The harness needs the optional `livekit` extra.
pytest.importorskip("livekit.agents")
from vbench.adapters.harnesses.livekit import LiveKitPipeline

UTTERANCE = Utterance("en-00", Language.EN, "", AudioClip.silence(500))
ARABIC = Utterance("ar-00", Language.AR, "", AudioClip.silence(300))
# FakeSTT final + FakeLLM first token + FakeTTS first byte, the floor for first audio.
FAKE_DELAYS_MS = 200 + 300 + 150
TURN_TIMEOUT_S = 10


def _providers(clock: Clock) -> Providers:
    return Providers(stt=FakeSTT(clock), llm=FakeLLM(clock), tts=FakeTTS(clock))


def _assert_ordered(t: TurnTimings) -> None:
    assert t.stt_first_partial_ms <= t.stt_final_ms <= t.llm_request_ms
    assert t.llm_request_ms <= t.llm_first_token_ms <= t.tts_request_ms
    assert t.tts_request_ms <= t.tts_first_byte_ms <= t.first_audio_ms


async def _run_turns(pipeline: LiveKitPipeline, turns: int) -> list[TurnTimings]:
    try:
        async with asyncio.timeout(TURN_TIMEOUT_S * turns):
            return [await pipeline.run(UTTERANCE) for _ in range(turns)]
    finally:
        await pipeline.aclose()


def _other_tasks() -> set[asyncio.Task[object]]:
    return {task for task in asyncio.all_tasks() if task is not asyncio.current_task()}


async def test_monotonic_turns_are_ordered_and_pay_every_provider_delay() -> None:
    clock = MonotonicClock()
    for t in await _run_turns(LiveKitPipeline(providers=_providers(clock), clock=clock), 3):
        _assert_ordered(t)
        assert t.stt_final_ms >= 200
        assert t.first_audio_ms >= FAKE_DELAYS_MS
    assert not _other_tasks()


async def test_virtual_clock_is_reproducible_across_turns_and_runs() -> None:
    runs: list[list[TurnTimings]] = []
    for _ in range(2):
        clock = VirtualClock()
        runs.append(await _run_turns(LiveKitPipeline(providers=_providers(clock), clock=clock), 3))
    first = runs[0][0]
    _assert_ordered(first)
    assert first.stt_first_partial_ms == 100
    assert first.stt_final_ms == 200
    assert first.llm_first_token_ms == 500
    assert first.first_audio_ms >= FAKE_DELAYS_MS
    assert all(t == first for run in runs for t in run)


@dataclass
class _RecordingLLM:
    inner: FakeLLM
    name: str = "recording-llm"
    seen: list[list[ChatMessage]] = field(default_factory=list[list[ChatMessage]])

    def stream(self, messages: Sequence[ChatMessage]) -> AsyncIterator[str]:
        self.seen.append(list(messages))
        return self.inner.stream(messages)


@dataclass
class _RecordingSTT:
    inner: FakeSTT
    name: str = "recording-stt"
    seen: list[tuple[int, int, Language]] = field(default_factory=list[tuple[int, int, Language]])

    def transcribe(
        self, pcm: bytes, sample_rate: int, language: Language
    ) -> AsyncIterator[Transcript]:
        self.seen.append((len(pcm), sample_rate, language))
        return self.inner.transcribe(pcm, sample_rate, language)


async def test_each_turn_sends_the_whole_utterance_and_only_this_turns_messages() -> None:
    clock = VirtualClock()
    stt, llm = _RecordingSTT(FakeSTT(clock)), _RecordingLLM(FakeLLM(clock))
    pipeline = LiveKitPipeline(providers=Providers(stt, llm, FakeTTS(clock)), clock=clock)
    try:
        async with asyncio.timeout(TURN_TIMEOUT_S):
            await pipeline.run(UTTERANCE)
            await pipeline.run(ARABIC)
    finally:
        await pipeline.aclose()
    assert stt.seen == [
        (len(UTTERANCE.audio.pcm), 16_000, Language.EN),
        (len(ARABIC.audio.pcm), 16_000, Language.AR),
    ]
    expected = turn_messages(FakeSTT(clock).fixed_text)
    assert llm.seen == [expected, expected]


class _ProviderDown(Exception):
    pass


@dataclass
class _FlakyLLM:
    inner: FakeLLM
    failures: int
    name: str = "flaky-llm"

    async def stream(self, messages: Sequence[ChatMessage]) -> AsyncIterator[str]:
        if self.failures:
            self.failures -= 1
            raise _ProviderDown
        async for delta in self.inner.stream(messages):
            yield delta


async def test_a_provider_error_fails_the_turn_and_the_next_turn_recovers() -> None:
    clock = MonotonicClock()
    llm = _FlakyLLM(FakeLLM(clock), failures=1)
    pipeline = LiveKitPipeline(
        providers=Providers(FakeSTT(clock), llm, FakeTTS(clock)), clock=clock
    )
    try:
        async with asyncio.timeout(TURN_TIMEOUT_S):
            with pytest.raises(_ProviderDown):
                await pipeline.run(UTTERANCE)
            _assert_ordered(await pipeline.run(UTTERANCE))
    finally:
        await pipeline.aclose()
    assert not _other_tasks()
