import io
import json
import tarfile
import wave
from pathlib import Path

import httpx
import pytest

from vbench.adapters.corpus_fetch import CorpusFetchError, fetch_corpus
from vbench.adapters.corpus_files import load_corpus, lock_drift, write_lock


def _wav() -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16_000)
        out.writeframes(b"\x00\x00" * 1600)
    return buffer.getvalue()


def _tsv(config: str, sentences: int) -> str:
    # Two speakers per sentence, as in FLEURS; only the first recording is selected.
    lines = [
        f"{1000 + i}\t{config}-{i}-{speaker}.wav\t{config} sentence {i}\tx\tx\t1600\tFEMALE"
        for i in range(sentences)
        for speaker in (0, 1)
    ]
    return "\n".join(lines) + "\n"


def _archive(config: str, sentences: int) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for i in range(sentences):
            for speaker in (0, 1):
                data = _wav()
                info = tarfile.TarInfo(f"test/{config}-{i}-{speaker}.wav")
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def _handler(request: httpx.Request) -> httpx.Response:
    parts = request.url.path.split("/")
    config = parts[-3] if parts[-2] == "audio" else parts[-2]
    if request.url.path.endswith(".tsv"):
        return httpx.Response(200, text=_tsv(config, 3))
    return httpx.Response(200, content=_archive(config, 3))


def _manifest(tmp_path: Path) -> Path:
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "source": "google/fleurs",
                "source_url": "https://example.test",
                "base_url": "https://hub.test/data",
                "license": "CC-BY-4.0",
                "attribution": "test",
                "split": "test",
                "offset": 0,
                "per_language": 2,
                "configs": {"en": "en_us", "ar": "ar_eg"},
            }
        )
    )
    return manifest


def test_fetch_produces_a_lock_that_loads_from_its_own_directory(tmp_path: Path) -> None:
    lock = tmp_path / "corpus" / "utterances.json"
    with httpx.Client(transport=httpx.MockTransport(_handler)) as client:
        corpus = fetch_corpus(_manifest(tmp_path), lock.parent, tmp_path / "corpus/cache", client)
    write_lock(lock, corpus)
    assert len(corpus.utterances) == 4
    assert [e.id for e in corpus.utterances] == ["en-1000", "en-1001", "ar-1000", "ar-1001"]
    assert corpus.utterances[0].audio == "cache/en/1000.wav"
    assert all(e.sha256 for e in corpus.utterances)
    loaded = load_corpus(lock)
    assert {u.language.value for u in loaded} == {"en", "ar"}
    assert loaded[0].text == "en_us sentence 0"
    assert loaded[0].audio.sample_rate == 16_000


def test_a_second_fetch_matches_the_committed_lock(tmp_path: Path) -> None:
    manifest = _manifest(tmp_path)
    with httpx.Client(transport=httpx.MockTransport(_handler)) as client:
        first = fetch_corpus(manifest, tmp_path, tmp_path / "cache", client)
        second = fetch_corpus(manifest, tmp_path, tmp_path / "cache2", client)
    assert [e.sha256 for e in first.utterances] == [e.sha256 for e in second.utterances]
    assert lock_drift(first, first) == []


def test_missing_clip_is_a_fetch_error(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(".tsv"):
            return httpx.Response(200, text=_tsv("en_us", 3))
        return httpx.Response(200, content=_archive("en_us", 1))

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(CorpusFetchError, match="not in the archive"),
    ):
        fetch_corpus(_manifest(tmp_path), tmp_path, tmp_path / "cache", client)
