"""OpenTelemetry wiring. Off unless VBENCH_OTEL_ENABLED=true (the `obs` compose profile).

The bench records its own per-stage histograms. Traces come from the harness SDKs, which
emit OpenTelemetry natively (LiveKit Agents, Pipecat); the raw baseline has no SDK, so it
gets one hand-written `invoke_agent raw` span per turn. Prompts and completions are never
recorded: LiveKit is told to strip PII and the raw span carries timings only.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass

from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.metrics import Histogram
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from vbench.config import Settings
from vbench.domain.stats import REPORTED_STAGES
from vbench.domain.timings import TurnTimings

SERVICE_NAME = "voice-latency-bench"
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


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return record.getMessage()


def configure_telemetry(settings: Settings) -> OtelTurnObserver | None:
    if not settings.otel_enabled:
        return None
    resource = Resource.create({"service.name": SERVICE_NAME})
    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(tracer_provider)
    reader = PeriodicExportingMetricReader(OTLPMetricExporter(), export_interval_millis=5000)
    metrics.set_meter_provider(MeterProvider(resource=resource, metric_readers=[reader]))
    _configure_livekit(tracer_provider)
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    _log.addHandler(handler)
    _log.setLevel(logging.INFO)
    meter = metrics.get_meter("vbench")
    return OtelTurnObserver(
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


def shutdown_telemetry() -> None:
    provider = trace.get_tracer_provider()
    if isinstance(provider, TracerProvider):
        provider.shutdown()
    meter_provider = metrics.get_meter_provider()
    if isinstance(meter_provider, MeterProvider):
        meter_provider.shutdown()


def _configure_livekit(tracer_provider: TracerProvider) -> None:
    try:
        from livekit.agents.telemetry import set_tracer_provider
    except ImportError:
        return
    set_tracer_provider(tracer_provider, allow_pii=False)
