"""Port wrappers that take every provider timestamp at the port boundary.

Every harness adapter wraps its providers with these, so the STT, LLM and TTS timestamps
are taken at the same place for every harness and only the glue between them differs.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass

from vbench.application.ports import (
    ChatMessage,
    Clock,
    LanguageModel,
    SpeechToText,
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
    """The three providers a harness is wired to. The same set is given to every harness."""

    stt: SpeechToText
    llm: LanguageModel
    tts: TextToSpeech


@dataclass(slots=True)
class InstrumentedTurn:
    """A recorder plus providers wrapped to mark it; one per turn."""

    recorder: TurnRecorder
    stt: InstrumentedSTT
    llm: InstrumentedLLM
    tts: InstrumentedTTS

    @classmethod
    def begin(cls, providers: Providers, clock: Clock) -> InstrumentedTurn:
        recorder = TurnRecorder(now_ns=clock.now_ns)
        recorder.start()
        return cls(
            recorder=recorder,
            stt=InstrumentedSTT(providers.stt, recorder),
            llm=InstrumentedLLM(providers.llm, recorder),
            tts=InstrumentedTTS(providers.tts, recorder),
        )

    def first_audio(self) -> None:
        """Call where the harness hands audio to its output transport."""
        self.recorder.mark(Stage.FIRST_AUDIO)


SYSTEM_PROMPT = "You are a voice assistant. Answer in one or two short sentences."


def turn_messages(transcript: str) -> list[ChatMessage]:
    return [ChatMessage("system", SYSTEM_PROMPT), ChatMessage("user", transcript)]
