import io
import json
import wave
from pathlib import Path

import httpx

from vbench.adapters.corpus_fetch import fetch_corpus
from vbench.adapters.corpus_files import load_corpus, lock_drift, write_lock


def _wav() -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16_000)
        out.writeframes(b"\x00\x00" * 1600)
    return buffer.getvalue()


def _handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/rows":
        config = request.url.params["config"]
        rows = [
            {
                "row_idx": i,
                "row": {
                    "id": 100 + i,
                    "transcription": "x",
                    "raw_transcription": f"{config} sentence {i}",
                    "audio": [
                        {"src": f"https://assets.test/{config}/{i}.wav", "type": "audio/wav"}
                    ],
                    "gender": 0,
                },
            }
            for i in range(int(request.url.params["length"]))
        ]
        return httpx.Response(200, json={"features": [], "rows": rows})
    return httpx.Response(200, content=_wav())


def _manifest(tmp_path: Path) -> Path:
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "source": "google/fleurs",
                "source_url": "https://example.test",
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
    assert corpus.utterances[0].audio == "cache/en/100.wav"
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
