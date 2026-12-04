"""LiveKit Agents harness: each turn runs through `AgentSession` + `Agent` (STT -> LLM -> TTS).

The providers are LiveKit plugins (`stt.STT`, `llm.LLM`, `tts.TTS`) that delegate to the
instrumented ports, on custom session I/O: an `AudioInput` yielding the utterance in 20 ms
frames and an `AudioOutput` sink. No room, server, VAD, turn-detector model or network;
outside a LiveKit job no trace exporter is configured. One session serves every turn; the
agent's chat context is reset after each, so the LLM sees only the system prompt and the
transcript.

End of turn: `turn_detection="manual"` (push-to-talk). Once LiveKit has taken every frame,
the turn clock starts (raw starts it with the whole utterance in hand) and
`commit_user_turn()` is called. The STT declares `manual_flush`, so LiveKit flushes its STT
pipeline and the stream transcribes the buffered utterance. Endpointing delay: `min_delay`
is 0.0 s, its minimum (LiveKit's default is 0.5 s), so no fixed wait follows the final
transcript. Interruption detection, preemptive generation and the user-away timer are off:
nothing in a benchmark turn should be mistaken for the user talking.

Barge-in: `session.interrupt(force=True)`, the call a push-to-talk app makes when the user
presses to talk over the agent. LiveKit cancels the speech and clears the audio output;
the reply goes silent at `_FirstAudioSink.clear_buffer`.

The rest is LiveKit's own: STT pipeline, end-of-turn task, speech scheduling, `llm_node`,
`tts.StreamAdapter` with its blingfire sentence tokenizer, `AudioEmitter` framing and audio
forwarding. First audio is marked when the first frame reaches `_FirstAudioSink`.

LiveKit runs LLM and TTS concurrently, so under `VirtualClock` a stage also counts the fake
sleeps of tasks running beside it (later LLM tokens, later TTS chunks): virtual timings are
reproducible but larger than raw's, and are not a measure of overhead.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Generator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Never

from livekit import rtc
from livekit.agents import (
    DEFAULT_API_CONNECT_OPTIONS,
    NOT_GIVEN,
    APIConnectOptions,
    NotGivenOr,
    llm,
    stt,
    tts,
    utils,
)
from livekit.agents.language import LanguageCode
from livekit.agents.voice import Agent, AgentSession, SpeechHandle, io

from vbench.application.barge_in import DEFAULT_AFTER_MS, ReplyEndedError, talk_over
from vbench.application.instrumented import SYSTEM_PROMPT, InstrumentedTurn, Providers
from vbench.application.ports import ChatMessage, Clock, Transcript
from vbench.application.speech import AudioFeed, speak
from vbench.domain.corpus import AudioClip, Language, Utterance
from vbench.domain.timings import TurnTimings

_FRAME_MS = 20
# A bound on the wait for the final transcript, not a delay: the commit proceeds once it
# arrives. LiveKit's 2 s default is shorter than a real STT may need for a long utterance.
_TRANSCRIPT_TIMEOUT_S = 60.0
_FINAL, _INTERIM = stt.SpeechEventType.FINAL_TRANSCRIPT, stt.SpeechEventType.INTERIM_TRANSCRIPT


@dataclass(slots=True)
class _TurnSlot:
    """The turn in flight, shared by the plugins. Holds the first provider error, if any."""

    turn: InstrumentedTurn | None = None
    language: Language = Language.EN
    error: BaseException | None = None
    failed: asyncio.Event = field(default_factory=asyncio.Event)

    def current(self) -> InstrumentedTurn:
        if self.turn is None:
            raise RuntimeError("LiveKit plugin called outside a benchmark turn")
        return self.turn

    @contextmanager
    def guard(self) -> Generator[InstrumentedTurn]:
        """Yield the current turn; record a provider error, which LiveKit would only log."""
        try:
            yield self.current()
        except Exception as error:
            if self.error is None:
                self.error = error
                self.failed.set()
            raise

    def begin(self, turn: InstrumentedTurn, language: Language) -> None:
        self.turn, self.language, self.error = turn, language, None
        self.failed.clear()


class _PortSTT(stt.STT[Never]):
    def __init__(self, slot: _TurnSlot, *, streaming: bool) -> None:
        super().__init__(
            capabilities=stt.STTCapabilities(
                streaming=True, interim_results=True, manual_flush=True, offline_recognize=False
            )
        )
        self._slot = slot
        self.streaming = streaming
        self._open_streams = 0
        self.stream_open = asyncio.Event()

    def _stream_closed(self) -> None:
        self._open_streams -= 1
        if not self._open_streams:
            self.stream_open.clear()

    async def _recognize_impl(
        self,
        buffer: utils.AudioBuffer,
        *,
        language: NotGivenOr[str] = NOT_GIVEN,
        conn_options: APIConnectOptions,
    ) -> stt.SpeechEvent:
        raise NotImplementedError("the benchmark STT only streams")

    def stream(
        self,
        *,
        language: NotGivenOr[str] = NOT_GIVEN,
        conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS,
    ) -> _PortSpeechStream:
        self._open_streams += 1
        self.stream_open.set()
        return _PortSpeechStream(stt=self, conn_options=conn_options, slot=self._slot)


class _PortSpeechStream(stt.RecognizeStream):
    """Buffers the utterance and transcribes it through the port when LiveKit flushes."""

    def __init__(self, *, stt: _PortSTT, conn_options: APIConnectOptions, slot: _TurnSlot) -> None:
        super().__init__(stt=stt, conn_options=conn_options)  # pyright: ignore[reportUnknownMemberType]  # LiveKit types it with a bare generic
        self._slot = slot
        self._owner = stt
        self._closed = False

    async def _run(self) -> None:
        if self._owner.streaming:
            await self._run_streaming()
            return
        pcm = bytearray()
        sample_rate = 0
        async for item in self._input_ch:
            if isinstance(item, rtc.AudioFrame):
                pcm += item.data.tobytes()
                sample_rate = item.sample_rate
            elif pcm:
                await self._transcribe(bytes(pcm), sample_rate)
                pcm.clear()

    async def _run_streaming(self) -> None:
        """Send each frame to the port as LiveKit forwards it; the flush ends the audio."""
        feed: AudioFeed | None = None
        listening: asyncio.Task[None] | None = None
        async for item in self._input_ch:
            if isinstance(item, rtc.AudioFrame):
                if feed is None:
                    feed = AudioFeed()
                    listening = asyncio.create_task(self._listen(feed, item.sample_rate))
                feed.put(item.data.tobytes())
            elif feed is not None and listening is not None:
                feed.end()
                await listening
                feed, listening = None, None
        if listening is not None:
            await utils.aio.cancel_and_wait(listening)

    async def _listen(self, feed: AudioFeed, sample_rate: int) -> None:
        language = self._slot.language
        with self._slot.guard() as turn:
            stt = turn.streaming_stt
            async for result in stt.transcribe_stream(feed, sample_rate, language):
                self._emit(result, language)

    async def _transcribe(self, pcm: bytes, sample_rate: int) -> None:
        language = self._slot.language
        with self._slot.guard() as turn:
            async for result in turn.stt.transcribe(pcm, sample_rate, language):
                self._emit(result, language)

    def _emit(self, result: Transcript, language: Language) -> None:
        data = stt.SpeechData(language=LanguageCode(language), text=result.text)
        kind = _FINAL if result.is_final else _INTERIM
        self._event_ch.send_nowait(stt.SpeechEvent(type=kind, alternatives=[data]))

    async def aclose(self) -> None:
        if not self._closed:
            self._closed = True
            self._owner._stream_closed()  # pyright: ignore[reportPrivateUsage]  # sibling class
        await super().aclose()


class _PortLLM(llm.LLM[Never]):
    def __init__(self, slot: _TurnSlot) -> None:
        super().__init__()
        self._slot = slot

    def chat(
        self,
        *,
        chat_ctx: llm.ChatContext,
        tools: list[llm.Tool] | None = None,
        conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS,
        parallel_tool_calls: NotGivenOr[bool] = NOT_GIVEN,
        tool_choice: NotGivenOr[llm.ToolChoice] = NOT_GIVEN,
        extra_kwargs: NotGivenOr[dict[str, object]] = NOT_GIVEN,
    ) -> _PortLLMStream:
        return _PortLLMStream(
            self, chat_ctx=chat_ctx, tools=tools or [], conn_options=conn_options, slot=self._slot
        )


def _port_messages(chat_ctx: llm.ChatContext) -> list[ChatMessage]:
    messages: list[ChatMessage] = []
    for message in chat_ctx.messages():
        role = "system" if message.role == "developer" else message.role
        messages.append(ChatMessage(role, message.text_content or ""))
    return messages


class _PortLLMStream(llm.LLMStream):
    def __init__(
        self,
        model: _PortLLM,
        *,
        chat_ctx: llm.ChatContext,
        tools: list[llm.Tool],
        conn_options: APIConnectOptions,
        slot: _TurnSlot,
    ) -> None:
        super().__init__(model, chat_ctx=chat_ctx, tools=tools, conn_options=conn_options)  # pyright: ignore[reportUnknownMemberType]  # LiveKit types it with a bare generic
        self._slot = slot

    async def _run(self) -> None:
        request_id = utils.shortuuid()
        with self._slot.guard() as turn:
            async for delta in turn.llm.stream(_port_messages(self._chat_ctx)):
                choice = llm.ChoiceDelta(role="assistant", content=delta)
                self._event_ch.send_nowait(llm.ChatChunk(id=request_id, delta=choice))


class _PortTTS(tts.TTS[Never]):
    """Non-streaming: LiveKit wraps it in `tts.StreamAdapter`, which splits sentences."""

    def __init__(self, slot: _TurnSlot, sample_rate: int) -> None:
        super().__init__(
            capabilities=tts.TTSCapabilities(streaming=False),
            sample_rate=sample_rate,
            num_channels=1,
        )
        self._slot = slot

    def synthesize(
        self, text: str, *, conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS
    ) -> _PortChunkedStream:
        return _PortChunkedStream(
            tts=self, input_text=text, conn_options=conn_options, slot=self._slot
        )


class _PortChunkedStream(tts.ChunkedStream):
    def __init__(
        self, *, tts: _PortTTS, input_text: str, conn_options: APIConnectOptions, slot: _TurnSlot
    ) -> None:
        super().__init__(tts=tts, input_text=input_text, conn_options=conn_options)  # pyright: ignore[reportUnknownMemberType]  # LiveKit types it with a bare generic
        self._slot = slot
        self._sample_rate = tts.sample_rate

    async def _run(self, output_emitter: tts.AudioEmitter) -> None:
        output_emitter.initialize(
            request_id=utils.shortuuid(),
            sample_rate=self._sample_rate,
            num_channels=1,
            mime_type="audio/pcm",
        )
        with self._slot.guard() as turn:
            async for chunk in turn.tts.synthesize(self.input_text, self._slot.language):
                output_emitter.push(chunk)
        output_emitter.flush()


class _UtteranceInput(io.AudioInput):
    """Yields queued frames; `drained()` returns once the session has taken all of them."""

    def __init__(self) -> None:
        super().__init__(label="vbench-utterance")
        self._frames: asyncio.Queue[rtc.AudioFrame] = asyncio.Queue()
        self._handed_out = False

    def feed(self, frames: Sequence[rtc.AudioFrame]) -> None:
        for frame in frames:
            self._frames.put_nowait(frame)

    async def drained(self) -> None:
        await self._frames.join()

    async def __anext__(self) -> rtc.AudioFrame:
        # The session pushes a frame before asking for the next one, so the previous
        # frame is in the session once this is called again.
        if self._handed_out:
            self._handed_out = False
            self._frames.task_done()
        frame = await self._frames.get()
        self._handed_out = True
        return frame


class _FirstAudioSink(io.AudioOutput):
    """Discards audio at once; marks first audio and reports each segment played out."""

    def __init__(self, slot: _TurnSlot) -> None:
        super().__init__(label="vbench-sink", capabilities=io.AudioOutputCapabilities(pause=False))
        self._slot = slot
        self._pushed = 0.0

    async def capture_frame(self, frame: rtc.AudioFrame) -> None:
        await super().capture_frame(frame)
        if self._pushed == 0.0:
            self._slot.current().first_audio()
            self.on_playback_started(created_at=time.time())
        self._pushed += frame.duration

    def flush(self) -> None:
        super().flush()
        self._finish(interrupted=False)

    def clear_buffer(self) -> None:
        if self._slot.turn is not None:
            self._slot.turn.audio_stopped()
        self._finish(interrupted=True)

    def _finish(self, *, interrupted: bool) -> None:
        if self._pushed:
            self.on_playback_finished(playback_position=self._pushed, interrupted=interrupted)
            self._pushed = 0.0


def _frames(clip: AudioClip) -> list[rtc.AudioFrame]:
    rate = clip.sample_rate
    return [rtc.AudioFrame(pcm, rate, 1, len(pcm) // 2) for pcm in clip.chunks(_FRAME_MS) if pcm]


@dataclass(frozen=True, slots=True)
class _Live:
    """A started session, reused across turns."""

    session: AgentSession[None]
    agent: Agent
    audio_in: _UtteranceInput
    stt: _PortSTT
    fresh_ctx: llm.ChatContext  # the agent's context before any turn: instructions only


async def _start(slot: _TurnSlot, providers: Providers) -> _Live:
    port_stt = _PortSTT(slot, streaming=providers.streaming_stt)
    session: AgentSession[None] = AgentSession(
        stt=port_stt,
        llm=_PortLLM(slot),
        tts=_PortTTS(slot, providers.tts.sample_rate),
        vad=None,
        turn_handling={
            "turn_detection": "manual",
            "endpointing": {"mode": "fixed", "min_delay": 0.0},
            "interruption": {"enabled": False, "resume_false_interruption": False},
            "preemptive_generation": {"enabled": False},
        },
        user_away_timeout=None,
        aec_warmup_duration=None,
        session_close_transcript_timeout=0.0,
    )
    audio_in = _UtteranceInput()
    session.input.audio = audio_in
    session.output.audio = _FirstAudioSink(slot)
    agent = Agent(instructions=SYSTEM_PROMPT)
    await session.start(agent, record=False)  # pyright: ignore[reportUnknownMemberType]  # LiveKit types it with a bare generic
    return _Live(session, agent, audio_in, port_stt, agent.chat_ctx.copy())


async def _unless_failed[T](slot: _TurnSlot, work: Awaitable[T]) -> T:
    """Await `work`, or raise the provider error as soon as one is recorded."""
    task = asyncio.ensure_future(work)
    failed = asyncio.ensure_future(slot.failed.wait())
    await asyncio.wait({task, failed}, return_when=asyncio.FIRST_COMPLETED)
    await utils.aio.cancel_and_wait(failed)
    if slot.error is not None:
        await utils.aio.cancel_and_wait(task)
        raise slot.error
    return task.result()


@dataclass(slots=True)
class LiveKitPipeline:
    providers: Providers
    clock: Clock
    harness: str = "livekit"
    barge_in_after_ms: float = DEFAULT_AFTER_MS
    _slot: _TurnSlot = field(default_factory=_TurnSlot)
    _live: _Live | None = None

    async def run(self, utterance: Utterance) -> TurnTimings:
        if self._live is None:
            self._live = await _start(self._slot, self.providers)
        live = self._live
        try:
            if self.providers.streaming_stt:
                turn = await self._speak(live, utterance)
            else:
                turn = await self._hand_over(live, utterance)
            await self._commit_and_play(live, turn)
        except BaseException:
            await self.aclose()  # a provider error can stop LiveKit's STT pipeline for good
            raise
        finally:
            self._slot.turn = None
        await live.agent.update_chat_ctx(live.fresh_ctx)
        return turn.recorder.timings()

    async def _hand_over(self, live: _Live, utterance: Utterance) -> InstrumentedTurn:
        """Batch STT: the turn starts once LiveKit has taken every frame of the utterance."""
        live.audio_in.feed(_frames(utterance.audio))
        await live.audio_in.drained()
        await live.stt.stream_open.wait()
        turn = InstrumentedTurn.begin(self.providers, self.clock)
        self._slot.begin(turn, utterance.language)
        return turn

    async def _speak(self, live: _Live, utterance: Utterance) -> InstrumentedTurn:
        """Streaming STT: feed each 20 ms frame as it is spoken; the turn starts when the
        last one is handed to LiveKit, and the commit follows once LiveKit has taken it."""
        await live.stt.stream_open.wait()
        turn = InstrumentedTurn.open(self.providers, self.clock)
        self._slot.begin(turn, utterance.language)
        rate = utterance.audio.sample_rate
        async for chunk in speak(utterance.audio, self.clock, turn.end_of_speech):
            live.audio_in.feed([rtc.AudioFrame(chunk, rate, 1, len(chunk) // 2)])
        await live.audio_in.drained()
        return turn

    async def _commit_and_play(self, live: _Live, turn: InstrumentedTurn) -> None:
        commit = live.session.commit_user_turn(
            transcript_timeout=_TRANSCRIPT_TIMEOUT_S, return_handle=True
        )
        result = await _unless_failed(self._slot, commit)
        if result.speech_handle is not None:
            await self._play_until_barge_in(live, result.speech_handle, turn)

    async def _play_until_barge_in(
        self, live: _Live, speech: SpeechHandle, turn: InstrumentedTurn
    ) -> None:
        """The user talks over the reply as a push-to-talk app reports it: `interrupt()`.
        `force` because interruption detection is off. LiveKit clears the audio output,
        which is where the reply goes silent."""
        playout = asyncio.ensure_future(speech.wait_for_playout())
        user = asyncio.ensure_future(talk_over(turn, self.clock, self.barge_in_after_ms))
        try:
            await _unless_failed(
                self._slot, asyncio.wait({playout, user}, return_when=asyncio.FIRST_COMPLETED)
            )
            if not user.done():
                raise ReplyEndedError(self.barge_in_after_ms)
            await _unless_failed(self._slot, live.session.interrupt(force=True))
            await _unless_failed(self._slot, playout)
        finally:
            user.cancel()
            playout.cancel()

    async def aclose(self) -> None:
        if self._live is not None:
            await self._live.session.aclose()
            self._live = None
