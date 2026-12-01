"""Split a streamed reply into sentences so TTS can start before the reply ends."""

from __future__ import annotations

import re
from collections.abc import AsyncIterable, AsyncIterator

_SENTENCE_END = re.compile(r"[.!?؟።]\s")


async def sentences(deltas: AsyncIterable[str]) -> AsyncIterator[str]:
    buffer = ""
    async for delta in deltas:
        buffer += delta
        while match := _SENTENCE_END.search(buffer):
            sentence, buffer = buffer[: match.end()].strip(), buffer[match.end() :]
            if sentence:
                yield sentence
    if buffer.strip():
        yield buffer.strip()
