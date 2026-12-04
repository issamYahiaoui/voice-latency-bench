import asyncio

from vbench.adapters.clock import VirtualClock
from vbench.adapters.providers.fake import FakeLLM, FakeSTT, FakeTTS
from vbench.application.barge_in import talk_over
from vbench.application.instrumented import InstrumentedTurn, Providers
from vbench.domain.timings import Stage


def _turn(clock: VirtualClock) -> InstrumentedTurn:
    providers = Providers(stt=FakeSTT(clock), llm=FakeLLM(clock), tts=FakeTTS(clock))
    return InstrumentedTurn.begin(providers, clock)


async def test_the_user_talks_over_the_reply_after_its_first_audio() -> None:
    clock = VirtualClock()
    turn = _turn(clock)
    user = asyncio.create_task(talk_over(turn, clock, after_ms=100))
    await clock.sleep(0.5)
    assert not turn.barged_in  # nothing audible yet
    turn.first_audio()
    await user
    assert turn.barged_in


async def test_audio_after_the_stop_moves_the_stop() -> None:
    clock = VirtualClock()
    turn = _turn(clock)
    turn.first_audio()
    turn.audio_stopped()  # before any barge-in: an ordinary end of playback
    assert not turn.recorder.has(Stage.STOP_AUDIO)
    turn.barge_in()
    await clock.sleep(0.01)
    turn.audio_stopped()
    await clock.sleep(0.02)
    turn.first_audio()  # the harness let one more chunk out
    for stage in Stage:
        turn.recorder.mark(stage)
    timings = turn.recorder.timings()
    assert timings.stop_ms == 30
