from vbench.application.evals import export_wer
from vbench.application.results import ResultsDocument, RunMeta, WerResult

WER = [
    WerResult(stt="deepgram-nova-3", language="en", wer=0.08, utterances=20),
    WerResult(stt="deepgram-nova-3", language="ar", wer=0.21, utterances=20),
]


def _doc(wer: list[WerResult]) -> ResultsDocument:
    return ResultsDocument(
        meta=RunMeta(
            created_at="2026-12-14T08:00:00+00:00",
            commit="abc1234",
            machine="test",
            python="3.12",
            clock="monotonic",
            barge_in_after_ms=100,
            runs=30,
            warmup=5,
            providers={"stt": "deepgram-nova-3", "llm": "fake-llm", "tts": "fake-tts"},
        ),
        groups=[],
        overhead=[],
        wer=wer,
        samples=[],
    )


class ListSink:
    def __init__(self) -> None:
        self.received: list[tuple[WerResult, str]] = []

    def on_wer(self, result: WerResult, commit: str) -> None:
        self.received.append((result, commit))


def test_every_wer_is_sent_with_the_run_commit() -> None:
    sink = ListSink()
    assert export_wer(_doc(WER), sink) == 2
    assert sink.received == [(WER[0], "abc1234"), (WER[1], "abc1234")]


def test_a_run_without_wer_sends_nothing() -> None:
    sink = ListSink()
    assert export_wer(_doc([]), sink) == 0
    assert sink.received == []
