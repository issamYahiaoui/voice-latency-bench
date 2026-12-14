"""The OpenTelemetry sink against an in-memory log exporter: no collector needed."""

import json

import pytest
from opentelemetry.sdk._logs import LoggerProvider
from opentelemetry.sdk._logs.export import InMemoryLogRecordExporter, SimpleLogRecordProcessor

from vbench.adapters.telemetry import EVALUATION_EVENT, OtelEvaluationSink
from vbench.application.results import WerResult


def test_wer_is_emitted_as_a_genai_evaluation_event_with_the_commit(
    caplog: pytest.LogCaptureFixture,
) -> None:
    exporter = InMemoryLogRecordExporter()
    provider = LoggerProvider()
    provider.add_log_record_processor(SimpleLogRecordProcessor(exporter))
    sink = OtelEvaluationSink(provider.get_logger("test"))

    with caplog.at_level("INFO", logger="vbench.turn"):
        sink.on_wer(WerResult(stt="openai-stt", language="ar", wer=0.25, utterances=20), "abc1234")

    (record,) = [r.log_record for r in exporter.get_finished_logs()]
    assert record.event_name == EVALUATION_EVENT == "gen_ai.evaluation.result"
    attributes = dict(record.attributes or {})
    assert attributes["gen_ai.evaluation.name"] == "word_error_rate"
    assert attributes["gen_ai.evaluation.score.value"] == 0.25
    assert attributes["vcs.ref.head.revision"] == "abc1234"
    assert attributes["vbench.stt"] == "openai-stt"
    assert attributes["vbench.language"] == "ar"
    assert attributes["vbench.utterances"] == 20
    assert "20 ar utterances" in str(attributes["gen_ai.evaluation.explanation"])

    line = json.loads(caplog.records[-1].getMessage())
    assert line["event"] == "gen_ai.evaluation.result"
    assert line["vcs.ref.head.revision"] == "abc1234"
