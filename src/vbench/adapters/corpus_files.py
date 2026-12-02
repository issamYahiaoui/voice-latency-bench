"""Corpus manifest and lock file, loading WAV audio, and synthetic silent clips.

The manifest (`corpus/manifest.json`) states the source, licence and selection rule. The lock
file (`corpus/utterances.json`, committed) records what that rule selected: id, language,
transcript, audio path relative to the lock file, and the SHA-256 of the audio. Audio itself
lives in `corpus/cache/` and is not committed.
"""

from __future__ import annotations

import hashlib
import wave
from collections import Counter
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from vbench.domain.corpus import AudioClip, Language, Utterance


class CorpusManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    source_url: str
    base_url: str
    license: str
    attribution: str
    split: str
    offset: int
    per_language: int
    configs: dict[Language, str]


class CorpusEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    language: Language
    text: str
    audio: str
    sha256: str | None = None


class CorpusFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    license: str
    utterances: list[CorpusEntry]


class CorpusFormatError(Exception):
    """An audio file is not mono 16-bit PCM WAV, or does not match its recorded hash."""


class CorpusAudioMissingError(Exception):
    """The lock file names audio that has not been fetched yet."""


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_wav(path: Path, sha256: str | None = None) -> AudioClip:
    if not path.is_file():
        raise CorpusAudioMissingError(f"{path}: audio not found; run `vbench corpus fetch`")
    if sha256 is not None and sha256_hex(path.read_bytes()) != sha256:
        raise CorpusFormatError(f"{path}: SHA-256 does not match the lock file")
    with wave.open(str(path), "rb") as wav:
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
            raise CorpusFormatError(f"{path}: expected mono 16-bit PCM")
        return AudioClip(pcm=wav.readframes(wav.getnframes()), sample_rate=wav.getframerate())


def read_lock(path: Path) -> CorpusFile:
    return CorpusFile.model_validate_json(path.read_text(encoding="utf-8"))


def write_lock(path: Path, corpus: CorpusFile) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = corpus.model_dump_json(indent=2, exclude_none=True)
    path.write_text(text + "\n", encoding="utf-8")


def load_corpus(path: Path) -> list[Utterance]:
    corpus = read_lock(path)
    root = path.parent
    return [
        Utterance(
            id=e.id, language=e.language, text=e.text, audio=read_wav(root / e.audio, e.sha256)
        )
        for e in corpus.utterances
    ]


def lock_problems(lock: CorpusFile, manifest: CorpusManifest) -> list[str]:
    """What is wrong with a lock file for this manifest; empty when it is consistent."""
    problems: list[str] = []
    if lock.source != manifest.source_url:
        problems.append(f"source {lock.source!r} != manifest {manifest.source_url!r}")
    if lock.license != manifest.license:
        problems.append(f"license {lock.license!r} != manifest {manifest.license!r}")
    counts = Counter(e.language for e in lock.utterances)
    for language in manifest.configs:
        if counts[language] != manifest.per_language:
            problems.append(
                f"{language.value}: {counts[language]} utterances, manifest asks for "
                f"{manifest.per_language}"
            )
    extra = set(counts) - set(manifest.configs)
    problems.extend(f"{lang.value}: language not in the manifest" for lang in sorted(extra))
    ids = Counter(e.id for e in lock.utterances)
    problems.extend(f"{i}: duplicate id" for i, n in ids.items() if n > 1)
    problems.extend(f"{e.id}: empty transcript" for e in lock.utterances if not e.text.strip())
    problems.extend(f"{e.id}: no SHA-256" for e in lock.utterances if e.sha256 is None)
    return problems


def lock_drift(committed: CorpusFile, fetched: CorpusFile) -> list[str]:
    """Differences between the committed lock and a fresh fetch; empty when they agree."""
    old = {e.id: e for e in committed.utterances}
    new = {e.id: e for e in fetched.utterances}
    drift = [f"{i}: no longer selected" for i in sorted(old.keys() - new.keys())]
    drift += [f"{i}: newly selected" for i in sorted(new.keys() - old.keys())]
    for i in sorted(old.keys() & new.keys()):
        if old[i].text != new[i].text:
            drift.append(f"{i}: transcript changed")
        if old[i].sha256 != new[i].sha256:
            drift.append(f"{i}: audio changed")
    return drift


def synthetic_corpus(
    languages: list[Language], per_language: int, duration_ms: int
) -> list[Utterance]:
    clip = AudioClip.silence(duration_ms)
    return [
        Utterance(id=f"{lang.value}-{i:02d}", language=lang, text="", audio=clip)
        for lang in languages
        for i in range(per_language)
    ]
