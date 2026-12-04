"""Turn timing model: every timestamp is a monotonic offset from the turn's start."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum


class Stage(StrEnum):
    """Points in a voice turn where a timestamp is taken, in pipeline order."""

    STT_FIRST_PARTIAL = "stt_first_partial"
    STT_FINAL = "stt_final"
    LLM_REQUEST = "llm_request"
    LLM_FIRST_TOKEN = "llm_first_token"
    TTS_REQUEST = "tts_request"
    TTS_FIRST_BYTE = "tts_first_byte"
    FIRST_AUDIO = "first_audio"
    BARGE_IN = "barge_in"
    STOP_AUDIO = "stop_audio"


class MissingStageError(Exception):
    """A turn finished without recording a required stage."""

    def __init__(self, stages: list[Stage]) -> None:
        super().__init__(f"turn ended without stages: {', '.join(stages)}")
        self.stages = stages


@dataclass(frozen=True, slots=True)
class TurnTimings:
    """Milliseconds from the end of user speech to each stage of one turn.

    `barge_in_ms` is when the user starts talking over the reply, and `stop_audio_ms` when
    the harness has stopped handing reply audio to its output.
    """

    stt_first_partial_ms: float
    stt_final_ms: float
    llm_request_ms: float
    llm_first_token_ms: float
    tts_request_ms: float
    tts_first_byte_ms: float
    first_audio_ms: float
    barge_in_ms: float
    stop_audio_ms: float

    @property
    def provider_ms(self) -> float:
        """Time spent waiting on providers: STT final, LLM first token, TTS first byte."""
        llm_wait = self.llm_first_token_ms - self.llm_request_ms
        tts_wait = self.tts_first_byte_ms - self.tts_request_ms
        return self.stt_final_ms + llm_wait + tts_wait

    @property
    def glue_ms(self) -> float:
        """Time to first audio not spent waiting on a provider: the harness's own share."""
        return self.first_audio_ms - self.provider_ms

    @property
    def stop_ms(self) -> float:
        """Time to stop: from the user talking over the reply to the reply's audio stopping."""
        return self.stop_audio_ms - self.barge_in_ms

    def stage_ms(self, stage: Stage) -> float:
        value: float = getattr(self, f"{stage.value}_ms")
        return value


@dataclass(slots=True)
class TurnRecorder:
    """Records the first occurrence of each stage against a monotonic nanosecond clock.

    `start()` marks the end of user speech, the zero of every timing. A stage marked before
    it (a streaming STT partial heard while the user is still talking) gets a negative time.
    """

    now_ns: Callable[[], int]
    _start_ns: int | None = None
    _marks: dict[Stage, int] = field(default_factory=dict[Stage, int])

    def start(self) -> None:
        if self._start_ns is not None:
            raise RuntimeError("TurnRecorder.start called twice")
        self._start_ns = self.now_ns()

    def mark(self, stage: Stage) -> None:
        self._marks.setdefault(stage, self.now_ns())

    def remark(self, stage: Stage) -> None:
        """Move a stage to now: for a stage that is the last of several events."""
        self._marks[stage] = self.now_ns()

    def has(self, stage: Stage) -> bool:
        return stage in self._marks

    def timings(self) -> TurnTimings:
        if self._start_ns is None:
            raise RuntimeError("TurnRecorder.timings called before start")
        missing = [s for s in Stage if s not in self._marks]
        if missing:
            raise MissingStageError(missing)
        start = self._start_ns
        values = {f"{s.value}_ms": (self._marks[s] - start) / 1_000_000 for s in Stage}
        return TurnTimings(**values)
