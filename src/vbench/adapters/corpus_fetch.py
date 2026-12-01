"""Fetch the corpus named by corpus/manifest.json from the Hugging Face dataset viewer API.

The selection is a rule, not a hand-picked list: the first `per_language` rows of `split`
starting at `offset`, for each language's config. Audio and the lock file go to
corpus/cache/ (not committed); the manifest records the source and its licence.
"""

from __future__ import annotations

import io
import wave
from pathlib import Path

import httpx
from pydantic import BaseModel, ConfigDict

from vbench.adapters.corpus_files import CorpusEntry, CorpusFile
from vbench.domain.corpus import Language

ROWS_URL = "https://datasets-server.huggingface.co/rows"


class CorpusManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    source_url: str
    license: str
    attribution: str
    split: str
    offset: int
    per_language: int
    configs: dict[Language, str]


class AudioRef(BaseModel):
    src: str


class FleursRow(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int
    transcription: str
    raw_transcription: str
    audio: list[AudioRef]


class RowEnvelope(BaseModel):
    row_idx: int
    row: FleursRow


class RowsPage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    rows: list[RowEnvelope]


def _check_wav(data: bytes) -> None:
    with wave.open(io.BytesIO(data), "rb") as wav:
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
            raise ValueError("expected mono 16-bit PCM audio")


def fetch_corpus(manifest_path: Path, cache: Path, client: httpx.Client) -> CorpusFile:
    manifest = CorpusManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
    entries: list[CorpusEntry] = []
    for language, config in manifest.configs.items():
        response = client.get(
            ROWS_URL,
            params={
                "dataset": manifest.source,
                "config": config,
                "split": manifest.split,
                "offset": manifest.offset,
                "length": manifest.per_language,
            },
        )
        response.raise_for_status()
        page = RowsPage.model_validate_json(response.content)
        for envelope in page.rows:
            row = envelope.row
            audio = client.get(row.audio[0].src)
            audio.raise_for_status()
            _check_wav(audio.content)
            relative = Path(language.value) / f"{row.id}.wav"
            (cache / relative).parent.mkdir(parents=True, exist_ok=True)
            (cache / relative).write_bytes(audio.content)
            entries.append(
                CorpusEntry(
                    id=f"{language.value}-{row.id}",
                    language=language,
                    text=row.raw_transcription,
                    audio=relative.as_posix(),
                )
            )
    corpus = CorpusFile(source=manifest.source_url, license=manifest.license, utterances=entries)
    cache.mkdir(parents=True, exist_ok=True)
    (cache / "utterances.json").write_text(corpus.model_dump_json(indent=2), encoding="utf-8")
    return corpus
