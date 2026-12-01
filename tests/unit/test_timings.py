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
    }
    for stage, ms in marks.items():
        clock.t = ms * 1_000_000
        recorder.mark(stage)
    timings = recorder.timings()
    assert timings.provider_ms == pytest.approx(200 + 300 + 150)
    assert timings.glue_ms == pytest.approx(70)


def test_missing_stage_is_a_typed_error() -> None:
    recorder = TurnRecorder(now_ns=StepClock())
    recorder.start()
    recorder.mark(Stage.STT_FINAL)
    with pytest.raises(MissingStageError) as error:
        recorder.timings()
    assert Stage.FIRST_AUDIO in error.value.stages


def test_mark_before_start_fails() -> None:
    with pytest.raises(RuntimeError):
        TurnRecorder(now_ns=StepClock()).mark(Stage.STT_FINAL)
