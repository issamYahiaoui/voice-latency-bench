"""Pipecat harness: one voice turn through a real Pipecat pipeline.

The pipeline is Pipecat's own cascade, wired to our ports instead of network services:

    SegmentedSTTService -> LLMUserAggregator -> LLMService -> TTSService -> output
    -> LLMAssistantAggregator

run by a `PipelineWorker` under a `WorkerRunner` (Pipecat 1.17's names for `PipelineTask`
and `PipelineRunner`). User turns come from external turn frames (no VAD model), the user
aggregator owns the LLM context and decides when to run the LLM, and the TTS service does
its own sentence aggregation. One pipeline is reused across turns.

Barge-in: `ProposedUserStartedSpeakingFrame`, as a speech service with its own turn
detection sends it. The user aggregator resolves it into a user turn and broadcasts an
`InterruptionFrame`, which cancels the LLM and TTS work in flight; the output goes silent
when that frame reaches it, as an output transport drops its queued audio there.
"""

# ruff: noqa: E402  (loguru is silenced before Pipecat logs its import banner)
from __future__ import annotations

from loguru import logger

logger.disable("pipecat")

import asyncio
from collections.abc import AsyncGenerator, Awaitable
from dataclasses import dataclass, field
from typing import Any

from pipecat.frames.frames import (
    ErrorFrame,
    Frame,
    InputAudioRawFrame,
    InterimTranscriptionFrame,
    InterruptionFrame,
    LLMContextFrame,
    LLMFullResponseEndFrame,
    LLMFullResponseStartFrame,
    OutputAudioRawFrame,
    ProposedUserStartedSpeakingFrame,
    StartFrame,
    TranscriptionFrame,
    TTSAudioRawFrame,
    TTSUpdateSettingsFrame,
    UserStartedSpeakingFrame,
    UserStoppedSpeakingFrame,
    VADUserStartedSpeakingFrame,
    VADUserStoppedSpeakingFrame,
)
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineParams, PipelineWorker
from pipecat.processors.aggregators.llm_context import (
    LLMContext,
    LLMSpecificMessage,
    standard_message_text,
)
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
    LLMUserAggregatorParams,
)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.services.llm_service import LLMService
from pipecat.services.settings import TTSSettings
from pipecat.services.stt_service import SegmentedSTTService, STTService
from pipecat.services.tts_service import TextAggregationMode, TTSService
from pipecat.transcriptions.language import Language as PipecatLanguage
from pipecat.turns.user_turn_strategies import ExternalUserTurnStrategies
from pipecat.utils.time import time_now_iso8601
from pipecat.workers.runner import WorkerRunner

from vbench.application.barge_in import DEFAULT_AFTER_MS, ReplyEndedError, talk_over
from vbench.application.instrumented import InstrumentedTurn, Providers, turn_messages
from vbench.application.ports import Clock
from vbench.application.speech import AudioFeed, speak
from vbench.domain.corpus import Language, Utterance
from vbench.domain.timings import TurnTimings

# Pipecat leaves `**kwargs` and event handlers unannotated, so the calls that pass
# through them carry `# pyright: ignore[reportUnknownMemberType]`.

# A safety net against a stuck pipeline, far above any real turn.
_TURN_TIMEOUT_S = 120.0
_INPUT_CHUNK_MS = 20


class PipecatTurnError(Exception):
    """The Pipecat pipeline failed or stopped before the turn finished."""


@dataclass(slots=True)
class _TurnSlot:
    """State shared between the harness and the processors for the turn in flight."""

    language: Language = Language.EN
    turn: InstrumentedTurn | None = None
    audio_expected: int = 0
    audio_received: int = 0
    audio_buffered: asyncio.Event = field(default_factory=asyncio.Event)
    done: asyncio.Future[None] | None = None
    silenced: asyncio.Event = field(default_factory=asyncio.Event)

    def open(self, utterance: Utterance) -> None:
        self.language = utterance.language
        self.turn = None
        self.audio_expected = len(utterance.audio.pcm)
        self.audio_received = 0
        self.audio_buffered.clear()
        self.silenced.clear()
        if self.audio_expected == 0:
            self.audio_buffered.set()
        self.done = asyncio.get_running_loop().create_future()

    def current(self) -> InstrumentedTurn:
        if self.turn is None:
            raise PipecatTurnError("pipeline produced output outside a turn")
        return self.turn

    def audio_in(self, size: int) -> None:
        self.audio_received += size
        if self.audio_received >= self.audio_expected:
            self.audio_buffered.set()

    def finish(self) -> None:
        if self.done is not None and not self.done.done():
            self.done.set_result(None)

    def fail(self, error: str) -> None:
        if self.done is not None and not self.done.done():
            self.done.set_exception(PipecatTurnError(error))


class _PortSTT(SegmentedSTTService):
    """Buffers the user's audio between speech frames, then calls the STT port once."""

    def __init__(self, slot: _TurnSlot, sample_rate: int) -> None:
        # The fakes and real ports take raw PCM with no padding; nothing downstream
        # needs the input audio. ttfs only tunes turn strategies we do not use.
        super().__init__(  # pyright: ignore[reportUnknownMemberType]
            sample_rate=sample_rate,
            trailing_silence_secs=0,
            audio_passthrough=False,
            ttfs_p99_latency=0.0,
        )
        self._slot = slot

    @property
    def wants_wav_segments(self) -> bool:
        return False

    async def process_audio_frame(self, frame: InputAudioRawFrame, direction: FrameDirection):
        await super().process_audio_frame(frame, direction)
        self._slot.audio_in(len(frame.audio))

    async def run_stt(self, audio: bytes) -> AsyncGenerator[Frame | None, None]:
        turn = self._slot.current()
        async for result in turn.stt.transcribe(audio, self.sample_rate, self._slot.language):
            if result.is_final:
                yield TranscriptionFrame(result.text, "", time_now_iso8601())
            else:
                yield InterimTranscriptionFrame(result.text, "", time_now_iso8601())


class _PortStreamingSTT(STTService):
    """Streams the user's audio to the STT port while they speak, as Pipecat's websocket
    STT services do: audio goes out per frame, transcripts come back on their own task,
    and the user stopping asks the service to finalize.
    """

    def __init__(self, slot: _TurnSlot, sample_rate: int) -> None:
        super().__init__(  # pyright: ignore[reportUnknownMemberType]
            sample_rate=sample_rate, audio_passthrough=False, ttfs_p99_latency=0.0
        )
        self._slot = slot
        self._feed: AudioFeed | None = None

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        if isinstance(frame, VADUserStartedSpeakingFrame):
            self._feed = AudioFeed()
            self.create_task(self._listen(self._feed), name="vbench_stt_stream")  # pyright: ignore[reportUnknownMemberType]
        await super().process_frame(frame, direction)
        if isinstance(frame, VADUserStoppedSpeakingFrame) and self._feed is not None:
            self.request_finalize()
            self._feed.end()
            self._feed = None

    async def run_stt(self, audio: bytes) -> AsyncGenerator[Frame | None, None]:
        if self._feed is not None:
            self._feed.put(audio)
        yield None

    async def _listen(self, feed: AudioFeed) -> None:
        turn = self._slot.current()
        stt = turn.streaming_stt
        try:
            async for result in stt.transcribe_stream(feed, self.sample_rate, self._slot.language):
                if result.is_final:
                    self.confirm_finalize()
                    await self.push_frame(TranscriptionFrame(result.text, "", time_now_iso8601()))
                else:
                    await self.push_frame(
                        InterimTranscriptionFrame(result.text, "", time_now_iso8601())
                    )
        except Exception as error:
            await self.push_error(f"{self}: transcription failed: {error}", exception=error)


class _PortLLM(LLMService):
    """Answers each context frame from the user aggregator through the LLM port."""

    def __init__(self, slot: _TurnSlot) -> None:
        super().__init__()  # pyright: ignore[reportUnknownMemberType]
        self._slot = slot

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMContextFrame):
            await self._respond(frame.context)
        else:
            await self.push_frame(frame, direction)

    async def _respond(self, context: LLMContext) -> None:
        turn = self._slot.current()
        await self.push_frame(LLMFullResponseStartFrame())
        try:
            async for delta in turn.llm.stream(turn_messages(_last_user_text(context))):
                if delta:
                    await self._push_llm_text(delta)
        except Exception as error:
            await self.push_error(f"{self}: completion failed: {error}", exception=error)
        finally:
            await self.push_frame(LLMFullResponseEndFrame())


def _last_user_text(context: LLMContext) -> str:
    for message in reversed(context.get_messages()):
        if not isinstance(message, LLMSpecificMessage) and message["role"] == "user":
            return standard_message_text(message)
    return ""


class _PortTTS(TTSService):
    """Synthesizes each sentence Pipecat's aggregator hands it through the TTS port."""

    def __init__(self, slot: _TurnSlot, sample_rate: int) -> None:
        super().__init__(  # pyright: ignore[reportUnknownMemberType]
            sample_rate=sample_rate,
            text_aggregation_mode=TextAggregationMode.SENTENCE,
            push_start_frame=True,
            push_stop_frames=True,
        )
        self._slot = slot
        self._port_rate = sample_rate

    async def run_tts(self, text: str, context_id: str) -> AsyncGenerator[Frame | None, None]:
        turn = self._slot.current()
        async for chunk in turn.tts.synthesize(text, self._slot.language):
            if chunk:
                yield TTSAudioRawFrame(chunk, self._port_rate, 1, context_id=context_id)


class _OutputSink(FrameProcessor):
    """Stands in for the output transport: the end of the audio path."""

    def __init__(self, slot: _TurnSlot) -> None:
        super().__init__()  # pyright: ignore[reportUnknownMemberType]
        self._slot = slot

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, OutputAudioRawFrame) and direction == FrameDirection.DOWNSTREAM:
            self._slot.current().first_audio()
        turn = self._slot.turn
        if isinstance(frame, InterruptionFrame) and turn is not None and turn.barged_in:
            # An output transport drops its queued audio here: the reply goes silent.
            turn.audio_stopped()
            self._slot.silenced.set()
        await self.push_frame(frame, direction)
        if isinstance(frame, LLMFullResponseEndFrame):
            # The TTS service emits the reply's end frame behind all of its audio.
            self._slot.finish()


class _Session:
    """One running pipeline, reused for every turn at one input sample rate."""

    def __init__(
        self, providers: Providers, clock: Clock, sample_rate: int, barge_in_after_ms: float
    ) -> None:
        self.providers = providers
        self.barge_in_after_ms = barge_in_after_ms
        self.clock = clock
        self.sample_rate = sample_rate
        self._slot = _TurnSlot()
        self._spoken_language: Language | None = None
        self._context = LLMContext()
        aggregators = LLMContextAggregatorPair(
            self._context,
            user_params=LLMUserAggregatorParams(user_turn_strategies=ExternalUserTurnStrategies()),
        )
        pipeline = Pipeline(
            [
                _PortStreamingSTT(self._slot, sample_rate)
                if providers.streaming_stt
                else _PortSTT(self._slot, sample_rate),
                aggregators.user(),
                _PortLLM(self._slot),
                _PortTTS(self._slot, providers.tts.sample_rate),
                _OutputSink(self._slot),
                aggregators.assistant(),
            ]
        )
        self._worker = PipelineWorker(
            pipeline,
            params=PipelineParams(
                audio_in_sample_rate=sample_rate,
                audio_out_sample_rate=providers.tts.sample_rate,
                enable_metrics=False,
                enable_usage_metrics=False,
                send_initial_empty_metrics=False,
            ),
            enable_rtvi=False,
            enable_turn_tracking=False,
            enable_tracing=False,
            idle_timeout_secs=None,
        )
        self._started = asyncio.Event()
        self._worker.add_event_handler("on_pipeline_started", self._on_started)  # pyright: ignore[reportUnknownMemberType]
        self._worker.add_event_handler("on_pipeline_error", self._on_error)  # pyright: ignore[reportUnknownMemberType]
        self._runner = WorkerRunner(handle_sigint=False, force_gc=False)
        self._runner_task: asyncio.Task[None] | None = None

    async def _on_started(self, _worker: PipelineWorker, _frame: StartFrame) -> None:
        self._started.set()

    async def _on_error(self, _worker: PipelineWorker, frame: ErrorFrame) -> None:
        self._slot.fail(frame.error)

    async def start(self) -> None:
        await self._runner.add_workers(self._worker)
        self._runner_task = asyncio.create_task(self._runner.run())
        await self._until(self._started.wait())

    async def run_turn(self, utterance: Utterance) -> TurnTimings:
        self._slot.open(utterance)
        self._context.set_messages([])
        frames: list[Frame] = []
        if utterance.language != self._spoken_language:
            # Retunes the TTS service's sentence aggregator to the reply's language.
            delta = TTSSettings(language=PipecatLanguage(utterance.language.value))
            frames.append(TTSUpdateSettingsFrame(delta=delta))
            self._spoken_language = utterance.language
        frames += [VADUserStartedSpeakingFrame(), UserStartedSpeakingFrame()]
        if self.providers.streaming_stt:
            turn = await self._speak(utterance, frames)
        else:
            turn = await self._hand_over(utterance, frames)
        await self._worker.queue_frames([VADUserStoppedSpeakingFrame(), UserStoppedSpeakingFrame()])
        await self._reply_until_barge_in(turn)
        self._slot.turn = None
        return turn.recorder.timings()

    async def _reply_until_barge_in(self, turn: InstrumentedTurn) -> None:
        """The user talks over the reply the way a speech service with its own turn
        detection reports it: a proposed turn start, which the user aggregator turns into
        an interruption. That user turn stays open until a transcript arrives, so the next
        utterance completes it, as the words after a barge-in would."""
        done = self._slot.done
        assert done is not None
        user = asyncio.ensure_future(talk_over(turn, self.clock, self.barge_in_after_ms))
        try:
            await self._until(asyncio.wait({done, user}, return_when=asyncio.FIRST_COMPLETED))
            barged_in = user.done()
        finally:
            user.cancel()
        if not barged_in:
            done.result()  # a pipeline error surfaces here
            raise ReplyEndedError(self.barge_in_after_ms)
        await self._worker.queue_frames([ProposedUserStartedSpeakingFrame()])
        await self._until(self._slot.silenced.wait())

    async def _hand_over(self, utterance: Utterance, frames: list[Frame]) -> InstrumentedTurn:
        """Batch STT: queue the whole utterance; the turn starts once the STT has all of it."""
        frames += [
            InputAudioRawFrame(chunk, utterance.audio.sample_rate, 1)
            for chunk in utterance.audio.chunks(_INPUT_CHUNK_MS)
        ]
        await self._worker.queue_frames(frames)
        await self._until(self._slot.audio_buffered.wait())
        turn = InstrumentedTurn.begin(self.providers, self.clock)
        self._slot.turn = turn
        return turn

    async def _speak(self, utterance: Utterance, frames: list[Frame]) -> InstrumentedTurn:
        """Streaming STT: queue each 20 ms frame as it is spoken; the turn starts when the
        last one is handed to the pipeline."""
        turn = InstrumentedTurn.open(self.providers, self.clock)
        self._slot.turn = turn
        await self._worker.queue_frames(frames)
        rate = utterance.audio.sample_rate
        async for chunk in speak(utterance.audio, self.clock, turn.end_of_speech):
            await self._worker.queue_frames([InputAudioRawFrame(chunk, rate, 1)])
        return turn

    async def _until(self, awaitable: Awaitable[Any]) -> None:
        """Wait for `awaitable`, failing if the pipeline stops first or never answers."""
        waiter = asyncio.ensure_future(awaitable)
        runner = self._runner_task
        pending: set[asyncio.Future[Any]] = {waiter} if runner is None else {waiter, runner}
        finished, _ = await asyncio.wait(
            pending, timeout=_TURN_TIMEOUT_S, return_when=asyncio.FIRST_COMPLETED
        )
        if waiter in finished:
            waiter.result()
            return
        waiter.cancel()
        reason = "stopped" if finished else f"did not answer within {_TURN_TIMEOUT_S:.0f}s"
        raise PipecatTurnError(f"pipecat pipeline {reason}")

    async def close(self) -> None:
        if self._runner_task is None:
            return
        await self._worker.stop_when_done()
        try:
            await asyncio.wait_for(asyncio.shield(self._runner_task), _TURN_TIMEOUT_S)
        except TimeoutError:
            await self._runner.cancel(reason="close timed out")
            await self._runner_task
        self._runner_task = None


class PipecatPipeline:
    harness = "pipecat"

    def __init__(
        self, providers: Providers, clock: Clock, barge_in_after_ms: float = DEFAULT_AFTER_MS
    ) -> None:
        self.providers = providers
        self.clock = clock
        self.barge_in_after_ms = barge_in_after_ms
        self._session: _Session | None = None

    async def run(self, utterance: Utterance) -> TurnTimings:
        session = await self._session_for(utterance.audio.sample_rate)
        return await session.run_turn(utterance)

    async def _session_for(self, sample_rate: int) -> _Session:
        if self._session is not None and self._session.sample_rate != sample_rate:
            await self.aclose()
        if self._session is None:
            session = _Session(self.providers, self.clock, sample_rate, self.barge_in_after_ms)
            await session.start()
            self._session = session
        return self._session

    async def aclose(self) -> None:
        session, self._session = self._session, None
        if session is not None:
            await session.close()
