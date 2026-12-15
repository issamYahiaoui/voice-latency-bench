"""Utterances and audio clips."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class Language(StrEnum):
    EN = "en"
    AR = "ar"
    FR = "fr"
    ES = "es"


@dataclass(frozen=True, slots=True)
class AudioClip:
    """Mono 16-bit little-endian PCM."""

    pcm: bytes
    sample_rate: int

    @property
    def duration_ms(self) -> float:
        return len(self.pcm) / 2 / self.sample_rate * 1000

    @classmethod
    def silence(cls, duration_ms: int, sample_rate: int = 16_000) -> AudioClip:
        samples = sample_rate * duration_ms // 1000
        return cls(pcm=b"\x00\x00" * samples, sample_rate=sample_rate)

    def chunks(self, chunk_ms: int = 20) -> list[bytes]:
        size = self.sample_rate * chunk_ms // 1000 * 2
        return [self.pcm[i : i + size] for i in range(0, len(self.pcm), size)]


@dataclass(frozen=True, slots=True)
class Utterance:
    id: str
    language: Language
    text: str
    audio: AudioClip
