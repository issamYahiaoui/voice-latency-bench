"""Fake STT, LLM and TTS with fixed, configurable latency."""

from __future__ import annotations

from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass

from vbench.application.ports import ChatMessage, Clock, Transcript
from vbench.domain.corpus import Language


@dataclass(slots=True)
class FakeSTT:
    """Returns `transcripts` keyed by language, or a fixed sentence when absent."""

    clock: Clock
    first_partial_ms: float = 100
    final_ms: float = 200
    name: str = "fake-stt"
    fixed_text: str = "what is the weather like today"

    async def transcribe(
        self, pcm: bytes, sample_rate: int, language: Language
    ) -> AsyncIterator[Transcript]:
        words = self.fixed_text.split()
        await self.clock.sleep(self.first_partial_ms / 1000)
        yield Transcript(" ".join(words[: max(1, len(words) // 2)]), is_final=False)
        await self.clock.sleep((self.final_ms - self.first_partial_ms) / 1000)
        yield Transcript(self.fixed_text, is_final=True)


@dataclass(slots=True)
class FakeStreamingSTT:
    """Listens while the user speaks.

    One partial once `first_partial_ms` of audio has arrived, then the final `final_ms`
    after the audio ends: `final_ms` is the endpointing latency, from end of speech.
    """

    clock: Clock
    first_partial_ms: float = 100
    final_ms: float = 200
    name: str = "fake-streaming-stt"
    fixed_text: str = "what is the weather like today"

    async def transcribe_stream(
        self, audio: AsyncIterator[bytes], sample_rate: int, language: Language
    ) -> AsyncIterator[Transcript]:
        words = self.fixed_text.split()
        partial = Transcript(" ".join(words[: max(1, len(words) // 2)]), is_final=False)
        heard_ms = 0.0
        sent_partial = False
        async for chunk in audio:
            heard_ms += len(chunk) / 2 / sample_rate * 1000
            if not sent_partial and heard_ms >= self.first_partial_ms:
                sent_partial = True
                yield partial
        await self.clock.sleep(self.final_ms / 1000)
        if not sent_partial:
            yield partial
        yield Transcript(self.fixed_text, is_final=True)


@dataclass(slots=True)
class FakeLLM:
    clock: Clock
    first_token_ms: float = 300
    token_interval_ms: float = 10
    reply: str = "It is sunny and warm. Expect a light breeze this afternoon."
    name: str = "fake-llm"

    async def stream(self, messages: Sequence[ChatMessage]) -> AsyncIterator[str]:
        await self.clock.sleep(self.first_token_ms / 1000)
        for i, word in enumerate(self.reply.split(" ")):
            if i:
                await self.clock.sleep(self.token_interval_ms / 1000)
            yield word if i == 0 else f" {word}"


@dataclass(slots=True)
class FakeTTS:
    clock: Clock
    first_byte_ms: float = 150
    chunk_interval_ms: float = 20
    chunks: int = 5
    sample_rate: int = 16_000
    name: str = "fake-tts"

    async def synthesize(self, text: str, language: Language) -> AsyncIterator[bytes]:
        chunk = b"\x01\x00" * (self.sample_rate // 50)  # 20 ms of audio
        await self.clock.sleep(self.first_byte_ms / 1000)
        for i in range(self.chunks):
            if i:
                await self.clock.sleep(self.chunk_interval_ms / 1000)
            yield chunk
