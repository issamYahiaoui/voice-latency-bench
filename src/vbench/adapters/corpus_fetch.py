"""Fetch the corpus named by corpus/manifest.json from the FLEURS files on the Hugging Face Hub.

The selection is a rule, not a hand-picked list: for each language's config, the first
`per_language` sentences of `{split}.tsv` from `offset`, one recording each (FLEURS has
several speakers per sentence; the first row of each sentence id is kept). Audio comes from
`audio/{split}.tar.gz`, read as a stream and closed once every selected clip is found. The
dataset viewer API answers 422 for FLEURS, so the raw files are read directly. Audio goes
to corpus/cache/ (not committed); the returned lock records each clip's path relative to
the lock file and its SHA-256.
"""

from __future__ import annotations

import io
import os
import tarfile
import wave
from collections.abc import Iterator
from pathlib import Path, PurePosixPath

import httpx
from pydantic import BaseModel, ConfigDict

from vbench.adapters.corpus_files import CorpusEntry, CorpusFile, CorpusManifest, sha256_hex
from vbench.domain.corpus import Language


class CorpusFetchError(Exception):
    """The source did not provide what the manifest selects."""


class TsvRow(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    file_name: str
    raw_transcription: str


class _StreamReader(io.RawIOBase):
    """A readable file over an iterator of byte chunks, for `tarfile` stream mode."""

    def __init__(self, chunks: Iterator[bytes]) -> None:
        self._chunks = chunks
        self._buffer = b""

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: bytearray | memoryview) -> int:  # type: ignore[override]
        while not self._buffer:
            chunk = next(self._chunks, None)
            if chunk is None:
                return 0
            self._buffer = chunk
        size = min(len(buffer), len(self._buffer))
        buffer[:size] = self._buffer[:size]
        self._buffer = self._buffer[size:]
        return size


def _check_wav(data: bytes, name: str) -> None:
    try:
        with wave.open(io.BytesIO(data), "rb") as wav:
            channels, width = wav.getnchannels(), wav.getsampwidth()
    except wave.Error as error:
        raise CorpusFetchError(f"{name}: not PCM WAV ({error})") from error
    if channels != 1 or width != 2:
        raise CorpusFetchError(
            f"{name}: {channels} channels, {width * 8}-bit; expected mono 16-bit"
        )


def parse_tsv(text: str, offset: int, count: int) -> list[TsvRow]:
    """First `count` distinct sentences after `offset`.

    FLEURS columns: sentence id, file name, raw transcription, normalised transcription, ...
    """
    rows: list[TsvRow] = []
    seen: set[str] = set()
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) < 3 or parts[0] in seen:
            continue
        seen.add(parts[0])
        rows.append(TsvRow(id=parts[0], file_name=parts[1], raw_transcription=parts[2]))
    selected = rows[offset : offset + count]
    if len(selected) < count:
        raise CorpusFetchError(f"only {len(selected)} rows after offset {offset}, need {count}")
    return selected


def _extract(client: httpx.Client, url: str, wanted: set[str]) -> dict[str, bytes]:
    found: dict[str, bytes] = {}
    with client.stream("GET", url) as response:
        response.raise_for_status()
        reader = io.BufferedReader(_StreamReader(response.iter_bytes()), buffer_size=1 << 16)
        with tarfile.open(fileobj=reader, mode="r|gz") as archive:
            for member in archive:
                name = PurePosixPath(member.name).name
                if member.isfile() and name in wanted:
                    data = archive.extractfile(member)
                    if data is not None:
                        found[name] = data.read()
                if len(found) == len(wanted):
                    break
    missing = wanted - found.keys()
    if missing:
        raise CorpusFetchError(f"{url}: {len(missing)} selected clips not in the archive")
    return found


def _fetch_language(
    manifest: CorpusManifest, language: Language, config: str, client: httpx.Client
) -> tuple[list[TsvRow], dict[str, bytes]]:
    base = f"{manifest.base_url}/{config}"
    tsv = client.get(f"{base}/{manifest.split}.tsv")
    tsv.raise_for_status()
    rows = parse_tsv(tsv.text, manifest.offset, manifest.per_language)
    audio = _extract(client, f"{base}/audio/{manifest.split}.tar.gz", {r.file_name for r in rows})
    return rows, audio


def fetch_corpus(
    manifest_path: Path, lock_dir: Path, cache: Path, client: httpx.Client
) -> CorpusFile:
    """Download the selected rows into `cache`; audio paths are relative to `lock_dir`."""
    manifest = CorpusManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
    entries: list[CorpusEntry] = []
    for language, config in manifest.configs.items():
        rows, audio = _fetch_language(manifest, language, config, client)
        for row in rows:
            data = audio[row.file_name]
            _check_wav(data, row.file_name)
            target = cache / language.value / f"{row.id}.wav"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            entries.append(
                CorpusEntry(
                    id=f"{language.value}-{row.id}",
                    language=language,
                    text=row.raw_transcription,
                    audio=Path(os.path.relpath(target.resolve(), lock_dir.resolve())).as_posix(),
                    sha256=sha256_hex(data),
                )
            )
    return CorpusFile(source=manifest.source_url, license=manifest.license, utterances=entries)
