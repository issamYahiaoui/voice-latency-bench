"""The user's side of a turn: audio delivered as it is spoken, for streaming STT."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field

from vbench.application.ports import Clock, SpeechToText, StreamingSpeechToText
from vbench.domain.corpus import AudioClip, Language

CHUNK_MS = 20


def _chunk_ns(chunk: bytes, sample_rate: int) -> int:
    return len(chunk) // 2 * 1_000_000_000 // sample_rate


async def speak(
    clip: AudioClip, clock: Clock, on_end_of_speech: Callable[[], None]
) -> AsyncIterator[bytes]:
    """Yield `clip` in 20 ms chunks at real-time pace on `clock`.

    Each chunk is released once its audio has been spoken, against a deadline from the
    first chunk so sleep overshoot does not accumulate. `on_end_of_speech` runs just before
    the last chunk is released: the instant the user stops talking.
    """
    chunks = [c for c in clip.chunks(CHUNK_MS) if c]
    if not chunks:
        on_end_of_speech()
        return
    deadline = clock.now_ns()
    for i, chunk in enumerate(chunks):
        deadline += _chunk_ns(chunk, clip.sample_rate)
        wait_ns = deadline - clock.now_ns()
        if wait_ns > 0:
            await clock.sleep(wait_ns / 1_000_000_000)
        if i == len(chunks) - 1:
            on_end_of_speech()
        yield chunk


@dataclass(slots=True)
class AudioFeed:
    """An async iterator of audio chunks filled from elsewhere: a harness's input path."""

    _queue: asyncio.Queue[bytes | None] = field(default_factory=asyncio.Queue[bytes | None])

    def put(self, chunk: bytes) -> None:
        self._queue.put_nowait(chunk)

    def end(self) -> None:
        self._queue.put_nowait(None)

    def __aiter__(self) -> AudioFeed:
        return self

    async def __anext__(self) -> bytes:
        chunk = await self._queue.get()
        if chunk is None:
            raise StopAsyncIteration
        return chunk


async def _chunks(clip: AudioClip) -> AsyncIterator[bytes]:
    for chunk in clip.chunks(CHUNK_MS):
        if chunk:
            yield chunk


async def final_transcript(
    stt: SpeechToText | StreamingSpeechToText, clip: AudioClip, language: Language
) -> str:
    """The final transcript of `clip`, unpaced: for word error rate, not for timing."""
    if isinstance(stt, StreamingSpeechToText):
        results = stt.transcribe_stream(_chunks(clip), clip.sample_rate, language)
    else:
        results = stt.transcribe(clip.pcm, clip.sample_rate, language)
    final = ""
    async for transcript in results:
        if transcript.is_final:
            final = transcript.text
    return final
