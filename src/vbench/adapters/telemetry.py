"""OpenTelemetry wiring. Off unless VBENCH_OTEL_ENABLED=true (the `obs` compose profile).

The bench records its own per-stage histograms, and sends each word error rate as a
`gen_ai.evaluation.result` event (an OpenTelemetry log record) carrying the git commit.
Traces come from the harness SDKs, which emit OpenTelemetry natively (LiveKit Agents,
Pipecat); the raw baseline has no SDK, so it gets one hand-written `invoke_agent raw` span
per turn. Prompts and completions are never recorded: LiveKit is told to strip PII and the
raw span carries timings only.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass

from opentelemetry import metrics, trace

# The logs API, which carries events, is still published under `_logs` in the Python SDK.
from opentelemetry._logs import (
    Logger,
    SeverityNumber,
    get_logger_provider,
    set_logger_provider,
)
from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.metrics import Histogram
from opentelemetry.sdk._logs import LoggerProvider
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from vbench.application.results import WerResult
from vbench.config import Settings
from vbench.domain.stats import REPORTED_STAGES
from vbench.domain.timings import TurnTimings

SERVICE_NAME = "voice-latency-bench"
EVALUATION_EVENT = "gen_ai.evaluation.result"
WER_EVALUATION = "word_error_rate"
_log = logging.getLogger("vbench.turn")


@dataclass(slots=True)
class OtelTurnObserver:
    """Records each measured turn as histogram points and one JSON log line."""

    stage_ms: Histogram
    glue_ms: Histogram
    stop_ms: Histogram

    def on_turn(
        self, harness: str, language: str, timings: TurnTimings, concurrency: int = 1
    ) -> None:
        base: dict[str, str | int] = {
            "harness": harness,
            "language": language,
            "concurrency": concurrency,
        }
        for stage in REPORTED_STAGES:
            self.stage_ms.record(timings.stage_ms(stage), {**base, "stage": stage.value})
        self.glue_ms.record(timings.glue_ms, base)
        self.stop_ms.record(timings.stop_ms, base)
        context = trace.get_current_span().get_span_context()
        _log.info(
            json.dumps(
                {
                    **base,
                    "event": "turn",
                    "trace_id": format(context.trace_id, "032x"),
                    "first_audio_ms": round(timings.first_audio_ms, 3),
                    "glue_ms": round(timings.glue_ms, 3),
                    "stop_ms": round(timings.stop_ms, 3),
                }
            )
        )


def wer_event_attributes(result: WerResult, commit: str) -> dict[str, str | int | float]:
    """GenAI evaluation attributes for one word error rate, plus the commit and the cell."""
    return {
        "gen_ai.evaluation.name": WER_EVALUATION,
        "gen_ai.evaluation.score.value": result.wer,
        "gen_ai.evaluation.explanation": (
            f"words substituted, deleted or inserted per reference word, by {result.stt} "
            f"over {result.utterances} {result.language} utterances"
        ),
        "vcs.ref.head.revision": commit,
        "vbench.stt": result.stt,
        "vbench.language": result.language,
        "vbench.utterances": result.utterances,
    }


@dataclass(slots=True)
class OtelEvaluationSink:
    """Emits each word error rate as a `gen_ai.evaluation.result` event and a JSON log line.

    WER is measured over the whole corpus, not one LLM call, so there is no GenAI span or
    response id to attach the event to; it carries the commit instead.
    """

    logger: Logger

    def on_wer(self, result: WerResult, commit: str) -> None:
        attributes = wer_event_attributes(result, commit)
        self.logger.emit(
            event_name=EVALUATION_EVENT,
            severity_number=SeverityNumber.INFO,
            attributes=attributes,
        )
        _log.info(json.dumps({"event": EVALUATION_EVENT, **attributes}))


@dataclass(frozen=True, slots=True)
class Telemetry:
    turns: OtelTurnObserver
    evals: OtelEvaluationSink


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return record.getMessage()


def configure_telemetry(settings: Settings) -> Telemetry | None:
    if not settings.otel_enabled:
        return None
    resource = Resource.create({"service.name": SERVICE_NAME})
    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(tracer_provider)
    reader = PeriodicExportingMetricReader(OTLPMetricExporter(), export_interval_millis=5000)
    metrics.set_meter_provider(MeterProvider(resource=resource, metric_readers=[reader]))
    logger_provider = LoggerProvider(resource=resource)
    logger_provider.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter()))
    set_logger_provider(logger_provider)
    _configure_livekit(tracer_provider)
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    _log.addHandler(handler)
    _log.setLevel(logging.INFO)
    meter = metrics.get_meter("vbench")
    turns = OtelTurnObserver(
        stage_ms=meter.create_histogram(
            "vbench.turn.stage", unit="ms", description="Time from end of speech to each stage"
        ),
        glue_ms=meter.create_histogram(
            "vbench.turn.glue", unit="ms", description="Time to first audio not spent on providers"
        ),
        stop_ms=meter.create_histogram(
            "vbench.turn.stop",
            unit="ms",
            description="Time to stop the reply's audio after the user talks over it",
        ),
    )
    return Telemetry(turns=turns, evals=OtelEvaluationSink(logger_provider.get_logger("vbench")))


def shutdown_telemetry() -> None:
    provider = trace.get_tracer_provider()
    if isinstance(provider, TracerProvider):
        provider.shutdown()
    meter_provider = metrics.get_meter_provider()
    if isinstance(meter_provider, MeterProvider):
        meter_provider.shutdown()
    logger_provider = get_logger_provider()
    if isinstance(logger_provider, LoggerProvider):
        logger_provider.shutdown()


def _configure_livekit(tracer_provider: TracerProvider) -> None:
    try:
        from livekit.agents.telemetry import set_tracer_provider
    except ImportError:
        return
    set_tracer_provider(tracer_provider, allow_pii=False)
