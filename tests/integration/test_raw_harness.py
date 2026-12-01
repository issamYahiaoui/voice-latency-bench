from vbench.adapters.clock import MonotonicClock, VirtualClock
from vbench.adapters.harnesses.raw import RawPipeline
from vbench.adapters.providers.fake import FakeLLM, FakeSTT, FakeTTS
from vbench.application.instrumented import Providers
from vbench.application.ports import Clock
from vbench.domain.corpus import AudioClip, Language, Utterance

UTTERANCE = Utterance("en-00", Language.EN, "", AudioClip.silence(500))


def _providers(clock: Clock) -> Providers:
    return Providers(stt=FakeSTT(clock), llm=FakeLLM(clock), tts=FakeTTS(clock))


async def test_virtual_clock_gives_exact_stage_times() -> None:
    clock = VirtualClock()
    timings = await RawPipeline(_providers(clock), clock).run(UTTERANCE)
    assert timings.stt_first_partial_ms == 100
    assert timings.stt_final_ms == 200
    assert timings.llm_first_token_ms == 500
    # First sentence "It is sunny and warm." completes when the next word arrives: +50 ms.
    assert timings.tts_request_ms == 550
    assert timings.first_audio_ms == 700


async def test_monotonic_clock_never_beats_the_fake_delays() -> None:
    clock = MonotonicClock()
    pipeline = RawPipeline(_providers(clock), clock)
    for _ in range(3):
        t = await pipeline.run(UTTERANCE)
        assert t.stt_final_ms >= 200
        assert t.first_audio_ms >= 700
        assert t.stt_first_partial_ms <= t.stt_final_ms <= t.llm_request_ms
        assert t.llm_first_token_ms <= t.tts_request_ms <= t.tts_first_byte_ms <= t.first_audio_ms
