"""Load utterances from the corpus lock file and WAV files, or synthesise silent ones."""

from __future__ import annotations

import wave
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from vbench.domain.corpus import AudioClip, Language, Utterance


class CorpusEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    language: Language
    text: str
    audio: str


class CorpusFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    license: str
    utterances: list[CorpusEntry]


class CorpusFormatError(Exception):
    """An audio file is not mono 16-bit PCM WAV."""


def read_wav(path: Path) -> AudioClip:
    with wave.open(str(path), "rb") as wav:
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
            raise CorpusFormatError(f"{path}: expected mono 16-bit PCM")
        return AudioClip(pcm=wav.readframes(wav.getnframes()), sample_rate=wav.getframerate())


def load_corpus(path: Path) -> list[Utterance]:
    corpus = CorpusFile.model_validate_json(path.read_text(encoding="utf-8"))
    root = path.parent
    return [
        Utterance(id=e.id, language=e.language, text=e.text, audio=read_wav(root / e.audio))
        for e in corpus.utterances
    ]


def synthetic_corpus(
    languages: list[Language], per_language: int, duration_ms: int
) -> list[Utterance]:
    clip = AudioClip.silence(duration_ms)
    return [
        Utterance(id=f"{lang.value}-{i:02d}", language=lang, text="", audio=clip)
        for lang in languages
        for i in range(per_language)
    ]
