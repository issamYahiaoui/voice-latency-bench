import pytest

from vbench.domain.timings import MissingStageError, Stage, TurnRecorder


class StepClock:
    def __init__(self) -> None:
        self.t = 0

    def __call__(self) -> int:
        return self.t


def test_recorder_keeps_first_mark_and_converts_to_ms() -> None:
    clock = StepClock()
    recorder = TurnRecorder(now_ns=clock)
    recorder.start()
    for i, stage in enumerate(Stage, start=1):
        clock.t = i * 1_000_000
        recorder.mark(stage)
    clock.t = 99_000_000
    recorder.mark(Stage.STT_FINAL)  # later mark ignored
    timings = recorder.timings()
    assert timings.stt_first_partial_ms == 1.0
    assert timings.stt_final_ms == 2.0
    assert timings.first_audio_ms == 7.0


def test_provider_and_glue_split() -> None:
    clock = StepClock()
    recorder = TurnRecorder(now_ns=clock)
    recorder.start()
    marks = {
        Stage.STT_FIRST_PARTIAL: 100,
        Stage.STT_FINAL: 200,
        Stage.LLM_REQUEST: 210,
        Stage.LLM_FIRST_TOKEN: 510,
        Stage.TTS_REQUEST: 560,
        Stage.TTS_FIRST_BYTE: 710,
        Stage.FIRST_AUDIO: 720,
        Stage.BARGE_IN: 820,
        Stage.STOP_AUDIO: 835,
    }
    for stage, ms in marks.items():
        clock.t = ms * 1_000_000
        recorder.mark(stage)
    timings = recorder.timings()
    assert timings.provider_ms == pytest.approx(200 + 300 + 150)
    assert timings.glue_ms == pytest.approx(70)
    assert timings.stop_ms == pytest.approx(15)


def test_remark_moves_a_stage_to_now() -> None:
    clock = StepClock()
    recorder = TurnRecorder(now_ns=clock)
    recorder.start()
    for stage in Stage:
        recorder.mark(stage)
    clock.t = 7_000_000
    recorder.remark(Stage.STOP_AUDIO)
    assert recorder.timings().stop_audio_ms == 7.0


def test_missing_stage_is_a_typed_error() -> None:
    recorder = TurnRecorder(now_ns=StepClock())
    recorder.start()
    recorder.mark(Stage.STT_FINAL)
    with pytest.raises(MissingStageError) as error:
        recorder.timings()
    assert Stage.FIRST_AUDIO in error.value.stages


def test_mark_before_end_of_speech_is_negative() -> None:
    clock = StepClock()
    recorder = TurnRecorder(now_ns=clock)
    clock.t = 1_000_000_000  # a streaming partial while the user is still talking
    recorder.mark(Stage.STT_FIRST_PARTIAL)
    clock.t = 1_500_000_000
    recorder.start()  # end of speech
    for i, stage in enumerate(list(Stage)[1:], start=1):
        clock.t = 1_500_000_000 + i * 1_000_000
        recorder.mark(stage)
    timings = recorder.timings()
    assert timings.stt_first_partial_ms == -500.0
    assert timings.stt_final_ms == 1.0


def test_timings_before_start_fails() -> None:
    recorder = TurnRecorder(now_ns=StepClock())
    recorder.mark(Stage.STT_FINAL)
    with pytest.raises(RuntimeError):
        recorder.timings()


def test_start_twice_fails() -> None:
    recorder = TurnRecorder(now_ns=StepClock())
    recorder.start()
    with pytest.raises(RuntimeError):
        recorder.start()
