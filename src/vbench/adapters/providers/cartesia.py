"""Cartesia text to speech over its streaming bytes endpoint (`POST /tts/bytes`)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass

import httpx

from vbench.domain.corpus import Language

# The API version the request body below follows; Cartesia selects behaviour by this header.
CARTESIA_VERSION = "2026-08-14"


def cartesia_client(api_key: str, base_url: str) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=base_url,
        headers={"Authorization": f"Bearer {api_key}", "Cartesia-Version": CARTESIA_VERSION},
        timeout=httpx.Timeout(60, connect=10),
    )


@dataclass(slots=True)
class CartesiaTTS:
    """Requests raw 16-bit little-endian PCM and yields it as it streams in."""

    client: httpx.AsyncClient
    model: str
    voice_id: str
    sample_rate: int = 24_000
    name: str = "cartesia-tts"

    async def synthesize(self, text: str, language: Language) -> AsyncIterator[bytes]:
        body = {
            "model_id": self.model,
            "transcript": text,
            "voice": {"id": self.voice_id},
            "language": language.value,
            "output_format": {
                "container": "raw",
                "encoding": "pcm_s16le",
                "sample_rate": self.sample_rate,
            },
        }
        async with self.client.stream("POST", "/tts/bytes", json=body) as response:
            response.raise_for_status()
            async for chunk in response.aiter_bytes():
                yield chunk
