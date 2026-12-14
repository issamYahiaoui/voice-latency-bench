# 4. Telemetry: SDK-native traces, bench metrics, GenAI conventions v0.1.0

Status: accepted

## Context

This project pins the OpenTelemetry GenAI semantic conventions at release v0.1.0 of
`open-telemetry/semantic-conventions-genai` and avoids hand-writing spans an SDK produces.

## Decision

- Pinned version: GenAI semantic conventions v0.1.0.
- LiveKit Agents and Pipecat emit their own traces; when telemetry is on, LiveKit gets our
  tracer provider with PII stripping (`allow_pii=False`).
- The raw baseline has no SDK, so it writes `invoke_agent raw` and `chat {model}` spans,
  carrying names and timings only.
- The bench records `vbench.turn.stage` and `vbench.turn.glue` histograms (ms) with
  `harness`, `language` and `stage` attributes, and one JSON log line per turn with the
  trace id. The Grafana dashboard `ops/grafana/dashboards/stages.json` is built on them.
- Word error rates are sent as `gen_ai.evaluation.result` events; see
  [ADR 14](0014-wer-as-evaluation-events.md).
- Off unless `VBENCH_OTEL_ENABLED=true`; OTLP goes to the collector of
  `docker compose --profile obs up` (`grafana/otel-lgtm`).

## Consequences

Traces differ in shape between harnesses because each SDK names its own spans; the
dashboard therefore uses the bench's metrics, which are identical across harnesses.
