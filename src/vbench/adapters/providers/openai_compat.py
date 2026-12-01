"""STT, LLM and TTS over any OpenAI-compatible API (contract C4: base URL and key)."""

from __future__ import annotations

import io
import wave
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass

from openai import AsyncOpenAI
from openai.types.chat import ChatCompletionMessageParam

from vbench.application.ports import ChatMessage, Transcript
from vbench.domain.corpus import Language


def wav_bytes(pcm: bytes, sample_rate: int) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(sample_rate)
        out.writeframes(pcm)
    return buffer.getvalue()


@dataclass(slots=True)
class OpenAISTT:
    client: AsyncOpenAI
    model: str
    name: str = "openai-stt"

    async def transcribe(
        self, pcm: bytes, sample_rate: int, language: Language
    ) -> AsyncIterator[Transcript]:
        stream = await self.client.audio.transcriptions.create(
            file=("utterance.wav", wav_bytes(pcm, sample_rate), "audio/wav"),
            model=self.model,
            language=language.value,
            stream=True,
        )
        text = ""
        async for event in stream:
            if event.type == "transcript.text.delta":
                text += event.delta
                yield Transcript(text, is_final=False)
            elif event.type == "transcript.text.done":
                yield Transcript(event.text, is_final=True)


def _message_param(message: ChatMessage) -> ChatCompletionMessageParam:
    match message.role:
        case "system":
            return {"role": "system", "content": message.content}
        case "user":
            return {"role": "user", "content": message.content}
        case "assistant":
            return {"role": "assistant", "content": message.content}


@dataclass(slots=True)
class OpenAILLM:
    client: AsyncOpenAI
    model: str
    name: str = "openai-llm"

    async def stream(self, messages: Sequence[ChatMessage]) -> AsyncIterator[str]:
        params = [_message_param(m) for m in messages]
        stream = await self.client.chat.completions.create(
            model=self.model, messages=params, stream=True
        )
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content


@dataclass(slots=True)
class OpenAITTS:
    """Requests raw PCM, which the API returns as 24 kHz mono 16-bit little-endian."""

    client: AsyncOpenAI
    model: str
    voice: str
    sample_rate: int = 24_000
    name: str = "openai-tts"

    async def synthesize(self, text: str, language: Language) -> AsyncIterator[bytes]:
        async with self.client.audio.speech.with_streaming_response.create(
            model=self.model, voice=self.voice, input=text, response_format="pcm"
        ) as response:
            async for chunk in response.iter_bytes():
                yield chunk
