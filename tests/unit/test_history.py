import pytest

from vbench.application.history import (
    HistoryDocument,
    InvalidVersionError,
    append_release,
    normalize_version,
    summarize,
)
from vbench.application.results import (
    GroupResult,
    OverheadResult,
    ResultsDocument,
    RunMeta,
    StageStats,
)


def _stats(p50: float, p95: float) -> StageStats:
    return StageStats(n=30, p50_ms=p50, p95_ms=p95, mean_ms=p50)


def _group(harness: str, language: str, first_audio: float) -> GroupResult:
    return GroupResult(
        harness=harness,
        language=language,
        stages={"first_audio": _stats(first_audio, first_audio + 1)},
        glue=_stats(50, 51),
        stop=_stats(10, 11),
    )


def _doc(commit: str = "abc1234", pipecat_first_audio: float = 705.0) -> ResultsDocument:
    return ResultsDocument(
        meta=RunMeta(
            created_at="2026-12-07T08:00:00+00:00",
            commit=commit,
            machine="test",
            python="3.12",
            clock="monotonic",
            barge_in_after_ms=100,
            runs=30,
            warmup=5,
            providers={"stt": "fake-stt", "llm": "fake-llm", "tts": "fake-tts"},
        ),
        groups=[_group("raw", "en", 702.0), _group("pipecat", "en", pipecat_first_audio)],
        overhead=[OverheadResult(harness="pipecat", language="en", p50_ms=3.0, p95_ms=4.5)],
        wer=[],
        samples=[],
    )


def test_summary_keeps_first_audio_and_overhead_per_harness() -> None:
    summary = summarize(_doc(), "v0.7.0")
    assert summary.version == "0.7.0"
    assert summary.commit == "abc1234"
    assert summary.runs == 30
    raw, pipecat = summary.points
    assert (raw.harness, raw.first_audio_p50_ms, raw.first_audio_p95_ms) == ("raw", 702.0, 703.0)
    assert raw.overhead_p50_ms is None
    assert (pipecat.overhead_p50_ms, pipecat.overhead_p95_ms) == (3.0, 4.5)


def test_groups_without_first_audio_are_left_out() -> None:
    doc = _doc()
    doc.groups[0].stages.pop("first_audio")
    assert [p.harness for p in summarize(doc, "1.0.0").points] == ["pipecat"]


@pytest.mark.parametrize("bad", ["", "latest", "1.2", "v1.2.3-rc.1", "1.2.3.4"])
def test_versions_must_be_major_minor_patch(bad: str) -> None:
    with pytest.raises(InvalidVersionError):
        normalize_version(bad)


def test_releases_are_ordered_by_version_not_by_text() -> None:
    history = HistoryDocument()
    for version in ("0.10.0", "0.2.0", "0.9.1"):
        history = append_release(history, summarize(_doc(), version))
    assert [r.version for r in history.releases] == ["0.2.0", "0.9.1", "0.10.0"]


def test_appending_the_same_version_replaces_it() -> None:
    history = append_release(HistoryDocument(), summarize(_doc("old"), "0.7.0"))
    history = append_release(history, summarize(_doc("new", 710.0), "0.7.0"))
    assert len(history.releases) == 1
    assert history.releases[0].commit == "new"
    assert history.releases[0].points[1].first_audio_p50_ms == 710.0


def test_history_round_trips_through_json() -> None:
    history = append_release(HistoryDocument(), summarize(_doc(), "0.7.0"))
    again = HistoryDocument.model_validate_json(history.model_dump_json())
    assert again == history
    assert again.schema_version == "1"


def test_summary_keeps_only_the_lowest_concurrency_level() -> None:
    doc = _doc()
    swept = doc.model_copy(
        update={
            "groups": [
                *doc.groups,
                _group("raw", "en", 900.0).model_copy(update={"concurrency": 16}),
                _group("pipecat", "en", 950.0).model_copy(update={"concurrency": 16}),
            ],
            "overhead": [
                *doc.overhead,
                OverheadResult(
                    harness="pipecat", language="en", concurrency=16, p50_ms=50, p95_ms=60
                ),
            ],
        }
    )
    summary = summarize(swept, "0.9.0")
    assert [(p.harness, p.first_audio_p50_ms) for p in summary.points] == [
        ("raw", 702.0),
        ("pipecat", 705.0),
    ]
    assert summary.points[1].overhead_p50_ms == 3.0
