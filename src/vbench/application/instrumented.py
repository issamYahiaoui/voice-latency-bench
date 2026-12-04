"""Port wrappers that take every provider timestamp at the port boundary.

Every harness adapter wraps its providers with these, so the STT, LLM and TTS timestamps
are taken at the same place for every harness and only the glue between them differs.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass, field

from vbench.application.ports import (
    ChatMessage,
    Clock,
    LanguageModel,
    SpeechToText,
    StreamingSpeechToText,
    TextToSpeech,
    Transcript,
)
from vbench.domain.corpus import Language
from vbench.domain.timings import Stage, TurnRecorder


@dataclass(slots=True)
class InstrumentedSTT:
    inner: SpeechToText
    recorder: TurnRecorder

    @property
    def name(self) -> str:
        return self.inner.name

    async def transcribe(
        self, pcm: bytes, sample_rate: int, language: Language
    ) -> AsyncIterator[Transcript]:
        async for transcript in self.inner.transcribe(pcm, sample_rate, language):
            self.recorder.mark(Stage.STT_FIRST_PARTIAL)
            if transcript.is_final:
                self.recorder.mark(Stage.STT_FINAL)
            yield transcript


@dataclass(slots=True)
class InstrumentedStreamingSTT:
    inner: StreamingSpeechToText
    recorder: TurnRecorder

    @property
    def name(self) -> str:
        return self.inner.name

    async def transcribe_stream(
        self, audio: AsyncIterator[bytes], sample_rate: int, language: Language
    ) -> AsyncIterator[Transcript]:
        async for transcript in self.inner.transcribe_stream(audio, sample_rate, language):
            self.recorder.mark(Stage.STT_FIRST_PARTIAL)
            if transcript.is_final:
                self.recorder.mark(Stage.STT_FINAL)
            yield transcript


class SttModeError(Exception):
    """A harness asked for the STT in a mode the configured provider does not offer."""


@dataclass(slots=True)
class InstrumentedLLM:
    inner: LanguageModel
    recorder: TurnRecorder

    @property
    def name(self) -> str:
        return self.inner.name

    async def stream(self, messages: Sequence[ChatMessage]) -> AsyncIterator[str]:
        self.recorder.mark(Stage.LLM_REQUEST)
        async for delta in self.inner.stream(messages):
            if delta:
                self.recorder.mark(Stage.LLM_FIRST_TOKEN)
            yield delta


@dataclass(slots=True)
class InstrumentedTTS:
    inner: TextToSpeech
    recorder: TurnRecorder

    @property
    def name(self) -> str:
        return self.inner.name

    @property
    def sample_rate(self) -> int:
        return self.inner.sample_rate

    async def synthesize(self, text: str, language: Language) -> AsyncIterator[bytes]:
        self.recorder.mark(Stage.TTS_REQUEST)
        async for chunk in self.inner.synthesize(text, language):
            if chunk:
                self.recorder.mark(Stage.TTS_FIRST_BYTE)
            yield chunk


@dataclass(frozen=True, slots=True)
class Providers:
    """The three providers a harness is wired to. The same set is given to every harness.

    `stt` is batch (`SpeechToText`, handed the finished utterance) or streaming
    (`StreamingSpeechToText`, fed the utterance in real time as it is spoken).
    """

    stt: SpeechToText | StreamingSpeechToText
    llm: LanguageModel
    tts: TextToSpeech

    @property
    def streaming_stt(self) -> bool:
        return isinstance(self.stt, StreamingSpeechToText)


@dataclass(slots=True)
class InstrumentedTurn:
    """A recorder plus providers wrapped to mark it; one per turn."""

    recorder: TurnRecorder
    _stt: InstrumentedSTT | InstrumentedStreamingSTT
    llm: InstrumentedLLM
    tts: InstrumentedTTS
    audio_started: asyncio.Event = field(default_factory=asyncio.Event)

    @classmethod
    def open(cls, providers: Providers, clock: Clock) -> InstrumentedTurn:
        """A turn whose user is about to speak; call `end_of_speech()` when they stop."""
        recorder = TurnRecorder(now_ns=clock.now_ns)
        stt = providers.stt
        return cls(
            recorder=recorder,
            _stt=InstrumentedStreamingSTT(stt, recorder)
            if isinstance(stt, StreamingSpeechToText)
            else InstrumentedSTT(stt, recorder),
            llm=InstrumentedLLM(providers.llm, recorder),
            tts=InstrumentedTTS(providers.tts, recorder),
        )

    @classmethod
    def begin(cls, providers: Providers, clock: Clock) -> InstrumentedTurn:
        """A turn whose user has just stopped speaking."""
        turn = cls.open(providers, clock)
        turn.end_of_speech()
        return turn

    def end_of_speech(self) -> None:
        """The zero of every timing in the turn."""
        self.recorder.start()

    @property
    def stt(self) -> InstrumentedSTT:
        if not isinstance(self._stt, InstrumentedSTT):
            raise SttModeError("the configured STT streams; use `streaming_stt`")
        return self._stt

    @property
    def streaming_stt(self) -> InstrumentedStreamingSTT:
        if not isinstance(self._stt, InstrumentedStreamingSTT):
            raise SttModeError("the configured STT is batch; use `stt`")
        return self._stt

    def first_audio(self) -> None:
        """Call for every chunk the harness hands to its output transport.

        Audio handed out after `audio_stopped()` moves the stop to now: the reply was not
        silenced yet.
        """
        self.recorder.mark(Stage.FIRST_AUDIO)
        self.audio_started.set()
        if self.recorder.has(Stage.STOP_AUDIO):
            self.recorder.remark(Stage.STOP_AUDIO)

    def barge_in(self) -> None:
        """The user starts talking over the reply."""
        self.recorder.mark(Stage.BARGE_IN)

    @property
    def barged_in(self) -> bool:
        return self.recorder.has(Stage.BARGE_IN)

    def audio_stopped(self) -> None:
        """Call where the harness stops or clears its audio output after a barge-in."""
        if self.barged_in:
            self.recorder.mark(Stage.STOP_AUDIO)


SYSTEM_PROMPT = "You are a voice assistant. Answer in one or two short sentences."


def turn_messages(transcript: str) -> list[ChatMessage]:
    return [ChatMessage("system", SYSTEM_PROMPT), ChatMessage("user", transcript)]
