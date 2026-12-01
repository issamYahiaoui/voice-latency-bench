import asyncio

import pytest

from vbench.adapters.clock import MonotonicClock, VirtualClock
from vbench.adapters.providers.fake import FakeLLM, FakeSTT, FakeTTS
from vbench.application.instrumented import Providers
from vbench.application.ports import Clock
from vbench.domain.corpus import AudioClip, Language, Utterance
from vbench.domain.timings import TurnTimings

# The harness needs the optional `pipecat` extra.
pytest.importorskip("pipecat")
from vbench.adapters.harnesses.pipecat import PipecatPipeline

STT_FINAL_MS = 200
LLM_FIRST_TOKEN_MS = 300
TTS_FIRST_BYTE_MS = 150
PROVIDER_DELAY_MS = STT_FINAL_MS + LLM_FIRST_TOKEN_MS + TTS_FIRST_BYTE_MS
TIMEOUT_S = 30

UTTERANCES = [
    Utterance("en-00", Language.EN, "", AudioClip.silence(500)),
    Utterance("ar-00", Language.AR, "", AudioClip.silence(700)),
    Utterance("en-01", Language.EN, "", AudioClip.silence(300)),
]


def _providers(clock: Clock) -> Providers:
    return Providers(
        stt=FakeSTT(clock, final_ms=STT_FINAL_MS),
        llm=FakeLLM(clock, first_token_ms=LLM_FIRST_TOKEN_MS),
        tts=FakeTTS(clock, first_byte_ms=TTS_FIRST_BYTE_MS),
    )


async def _run_all(clock: Clock) -> list[TurnTimings]:
    pipeline = PipecatPipeline(providers=_providers(clock), clock=clock)
    try:
        async with asyncio.timeout(TIMEOUT_S):
            return [await pipeline.run(utterance) for utterance in UTTERANCES]
    finally:
        async with asyncio.timeout(TIMEOUT_S):
            await pipeline.aclose()


def _assert_ordered(t: TurnTimings) -> None:
    assert t.stt_first_partial_ms <= t.stt_final_ms <= t.llm_request_ms
    assert t.llm_request_ms <= t.llm_first_token_ms <= t.tts_request_ms
    assert t.tts_request_ms <= t.tts_first_byte_ms <= t.first_audio_ms


@pytest.mark.parametrize("clock", [MonotonicClock(), VirtualClock()], ids=["monotonic", "virtual"])
async def test_turns_run_through_pipecat_in_stage_order(clock: Clock) -> None:
    for timings in await _run_all(clock):
        _assert_ordered(timings)
        assert timings.stt_final_ms >= STT_FINAL_MS
        assert timings.first_audio_ms >= PROVIDER_DELAY_MS


async def test_virtual_clock_repeats_exactly() -> None:
    first = await _run_all(VirtualClock())
    second = await _run_all(VirtualClock())
    assert first == second
    assert first[0].stt_final_ms == STT_FINAL_MS
    assert first[0].llm_first_token_ms == STT_FINAL_MS + LLM_FIRST_TOKEN_MS


async def test_aclose_leaves_no_tasks_behind() -> None:
    before = asyncio.all_tasks()
    await _run_all(MonotonicClock())
    assert asyncio.all_tasks() - before == set()
