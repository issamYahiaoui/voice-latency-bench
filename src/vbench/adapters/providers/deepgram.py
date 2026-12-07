"""Deepgram speech to text over its pre-recorded REST endpoint (`POST /v1/listen`)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass

import httpx
from pydantic import BaseModel, ConfigDict

from vbench.adapters.wav_convert import wav_bytes
from vbench.application.ports import Transcript
from vbench.domain.corpus import Language


class _Alternative(BaseModel):
    model_config = ConfigDict(extra="ignore")
    transcript: str = ""


class _Channel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    alternatives: list[_Alternative]


class _Results(BaseModel):
    model_config = ConfigDict(extra="ignore")
    channels: list[_Channel]


class ListenResponse(BaseModel):
    """The part of the `/v1/listen` response the bench reads."""

    model_config = ConfigDict(extra="ignore")
    results: _Results

    def transcript(self) -> str:
        if not self.results.channels or not self.results.channels[0].alternatives:
            return ""
        return self.results.channels[0].alternatives[0].transcript


def deepgram_client(api_key: str, base_url: str) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=base_url,
        headers={"Authorization": f"Token {api_key}"},
        timeout=httpx.Timeout(60, connect=10),
    )


@dataclass(slots=True)
class DeepgramSTT:
    """Sends the finished utterance as WAV and yields the transcript as one final.

    The pre-recorded endpoint returns no partials, so STT first partial equals STT final.
    """

    client: httpx.AsyncClient
    model: str
    name: str = "deepgram-stt"

    async def transcribe(
        self, pcm: bytes, sample_rate: int, language: Language
    ) -> AsyncIterator[Transcript]:
        response = await self.client.post(
            "/v1/listen",
            params={"model": self.model, "language": language.value, "smart_format": "true"},
            content=wav_bytes(pcm, sample_rate),
            headers={"Content-Type": "audio/wav"},
        )
        response.raise_for_status()
        yield Transcript(ListenResponse.model_validate_json(response.content).transcript(), True)
