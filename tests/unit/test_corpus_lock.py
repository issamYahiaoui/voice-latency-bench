import io
import wave
from pathlib import Path

import pytest
from typer.testing import CliRunner

from vbench.adapters.corpus_files import (
    CorpusAudioMissingError,
    CorpusEntry,
    CorpusFile,
    CorpusFormatError,
    CorpusManifest,
    load_corpus,
    lock_drift,
    lock_problems,
    sha256_hex,
    write_lock,
)
from vbench.cli import app
from vbench.domain.corpus import Language

MANIFEST = CorpusManifest(
    source="google/fleurs",
    source_url="https://example.test",
    base_url="https://hub.test/data",
    license="CC-BY-4.0",
    attribution="test",
    split="test",
    offset=0,
    per_language=1,
    configs={Language.EN: "en_us", Language.AR: "ar_eg"},
)


def _entry(id: str, language: Language, text: str = "hello", sha: str | None = "ab") -> CorpusEntry:
    return CorpusEntry(id=id, language=language, text=text, audio=f"cache/{id}.wav", sha256=sha)


def _lock(*entries: CorpusEntry) -> CorpusFile:
    return CorpusFile(source="https://example.test", license="CC-BY-4.0", utterances=list(entries))


def _wav() -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16_000)
        out.writeframes(b"\x01\x00" * 160)
    return buffer.getvalue()


def test_consistent_lock_has_no_problems() -> None:
    assert (
        lock_problems(_lock(_entry("en-1", Language.EN), _entry("ar-1", Language.AR)), MANIFEST)
        == []
    )


def test_lock_problems_name_each_inconsistency() -> None:
    lock = CorpusFile(
        source="https://elsewhere.test",
        license="CC-BY-SA-4.0",
        utterances=[
            _entry("en-1", Language.EN),
            _entry("en-1", Language.EN, text=" ", sha=None),
        ],
    )
    problems = lock_problems(lock, MANIFEST)
    assert any(p.startswith("source") for p in problems)
    assert any(p.startswith("license") for p in problems)
    assert "en: 2 utterances, manifest asks for 1" in problems
    assert "ar: 0 utterances, manifest asks for 1" in problems
    assert "en-1: duplicate id" in problems
    assert "en-1: empty transcript" in problems
    assert "en-1: no SHA-256" in problems


def test_drift_reports_selection_transcript_and_audio_changes() -> None:
    committed = _lock(_entry("en-1", Language.EN), _entry("en-2", Language.EN))
    fetched = _lock(
        _entry("en-1", Language.EN, text="changed", sha="cd"), _entry("en-3", Language.EN)
    )
    assert lock_drift(committed, fetched) == [
        "en-2: no longer selected",
        "en-3: newly selected",
        "en-1: transcript changed",
        "en-1: audio changed",
    ]


def test_load_checks_hash_and_reports_missing_audio(tmp_path: Path) -> None:
    data = _wav()
    (tmp_path / "cache").mkdir()
    (tmp_path / "cache" / "en-1.wav").write_bytes(data)
    lock = tmp_path / "utterances.json"

    write_lock(lock, _lock(_entry("en-1", Language.EN, sha=sha256_hex(data))))
    assert load_corpus(lock)[0].audio.duration_ms == 10

    write_lock(lock, _lock(_entry("en-1", Language.EN, sha="0" * 64)))
    with pytest.raises(CorpusFormatError, match="SHA-256"):
        load_corpus(lock)

    write_lock(lock, _lock(_entry("en-2", Language.EN)))
    with pytest.raises(CorpusAudioMissingError, match="vbench corpus fetch"):
        load_corpus(lock)


def test_cli_check_passes_and_fails(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.json"
    manifest.write_text(MANIFEST.model_dump_json())
    lock = tmp_path / "utterances.json"
    runner = CliRunner()

    write_lock(lock, _lock(_entry("en-1", Language.EN), _entry("ar-1", Language.AR)))
    ok = runner.invoke(app, ["corpus", "check", "--manifest", str(manifest), "--lock", str(lock)])
    assert ok.exit_code == 0, ok.output

    write_lock(lock, _lock(_entry("en-1", Language.EN)))
    bad = runner.invoke(app, ["corpus", "check", "--manifest", str(manifest), "--lock", str(lock)])
    assert bad.exit_code == 1
    assert "ar: 0 utterances" in bad.output
