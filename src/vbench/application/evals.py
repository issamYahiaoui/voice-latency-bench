"""Use case: hand the quality scores of a run to an evaluation sink, tagged with its commit."""

from __future__ import annotations

from typing import Protocol

from vbench.application.results import ResultsDocument, WerResult


class EvaluationSink(Protocol):
    """Receives one score per STT provider and language, e.g. to export it as an event."""

    def on_wer(self, result: WerResult, commit: str) -> None: ...


def export_wer(doc: ResultsDocument, sink: EvaluationSink) -> int:
    """Send every word error rate in `doc` to `sink`; returns how many were sent."""
    for result in doc.wer:
        sink.on_wer(result, doc.meta.commit)
    return len(doc.wer)
