"""Ports: the only way the application reaches clocks, providers and harnesses."""

from __future__ import annotations

from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from typing import Literal, Protocol, runtime_checkable

from vbench.domain.corpus import Language, Utterance
from vbench.domain.resources import ResourceUsage
from vbench.domain.timings import TurnTimings


class Clock(Protocol):
    """A monotonic clock. Adapters: real monotonic time, or virtual time for fakes."""

    def now_ns(self) -> int: ...

    async def sleep(self, seconds: float) -> None: ...


@dataclass(frozen=True, slots=True)
class Transcript:
    text: str
    is_final: bool


@dataclass(frozen=True, slots=True)
class ChatMessage:
    role: Literal["system", "user", "assistant"]
    content: str


class SpeechToText(Protocol):
    name: str

    def transcribe(
        self, pcm: bytes, sample_rate: int, language: Language
    ) -> AsyncIterator[Transcript]:
        """Transcribe one finished utterance; yield partials, then exactly one final."""
        ...


@runtime_checkable
class StreamingSpeechToText(Protocol):
    """STT that listens while the user speaks.

    `audio` yields mono 16-bit PCM chunks as they are spoken (20 ms each in a benchmark
    turn) and ends when the user stops. Partials may arrive at any time; exactly one final
    follows the end of `audio`.
    """

    name: str

    def transcribe_stream(
        self, audio: AsyncIterator[bytes], sample_rate: int, language: Language
    ) -> AsyncIterator[Transcript]: ...


class LanguageModel(Protocol):
    name: str

    def stream(self, messages: Sequence[ChatMessage]) -> AsyncIterator[str]:
        """Stream the reply as text deltas."""
        ...


class TextToSpeech(Protocol):
    name: str
    sample_rate: int

    def synthesize(self, text: str, language: Language) -> AsyncIterator[bytes]:
        """Stream mono 16-bit PCM at `sample_rate`."""
        ...


class ResourceMeter(Protocol):
    """Reads the CPU time and peak memory of this process. Adapter: `getrusage`."""

    name: str

    def sample(self) -> ResourceUsage: ...


class VoicePipeline(Protocol):
    """One harness wired to STT, LLM and TTS. Runs one turn and reports its timings."""

    harness: str

    async def run(self, utterance: Utterance) -> TurnTimings: ...

    async def aclose(self) -> None: ...
