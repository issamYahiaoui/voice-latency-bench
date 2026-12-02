"""Fetch the corpus named by corpus/manifest.json from the Hugging Face dataset viewer API.

The selection is a rule, not a hand-picked list: the first `per_language` rows of `split`
starting at `offset`, for each language's config. Audio goes to corpus/cache/ (not
committed); the returned lock records each clip's path relative to the lock file and its
SHA-256, so a later fetch can be checked against the committed lock.
"""

from __future__ import annotations

import io
import os
import wave
from pathlib import Path

import httpx
from pydantic import BaseModel, ConfigDict

from vbench.adapters.corpus_files import CorpusEntry, CorpusFile, CorpusManifest, sha256_hex

ROWS_URL = "https://datasets-server.huggingface.co/rows"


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


def fetch_corpus(
    manifest_path: Path, lock_dir: Path, cache: Path, client: httpx.Client
) -> CorpusFile:
    """Download the selected rows into `cache`; audio paths are relative to `lock_dir`."""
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
            target = cache / language.value / f"{row.id}.wav"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(audio.content)
            entries.append(
                CorpusEntry(
                    id=f"{language.value}-{row.id}",
                    language=language,
                    text=row.raw_transcription,
                    audio=Path(os.path.relpath(target.resolve(), lock_dir.resolve())).as_posix(),
                    sha256=sha256_hex(audio.content),
                )
            )
    return CorpusFile(source=manifest.source_url, license=manifest.license, utterances=entries)
