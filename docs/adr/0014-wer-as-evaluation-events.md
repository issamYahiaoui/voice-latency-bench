# 14. Word error rate as OpenTelemetry evaluation events

Status: accepted

## Context

Latency is in Grafana as metrics, but word error rate was only in the results JSON and the
Markdown report. A change that makes a harness faster while an STT provider gets worse on
Arabic would show in Grafana as an improvement. The GenAI semantic conventions pinned in
[ADR 4](0004-telemetry-from-the-sdks.md) (v0.1.0) define a `gen_ai.evaluation.result` event
for exactly this: a named score with an optional label and explanation.

## Decision

- Each `WerResult` (one STT provider and one language, over the whole corpus) becomes one
  `gen_ai.evaluation.result` event, emitted as an OpenTelemetry log record through the
  Python SDK's logs API and the OTLP HTTP log exporter, beside the existing traces and
  metrics. Attributes:
  - `gen_ai.evaluation.name` = `word_error_rate`;
  - `gen_ai.evaluation.score.value` = the rate (0.08 is 8%);
  - `gen_ai.evaluation.explanation` names the provider, the language and the number of
    utterances;
  - `vcs.ref.head.revision` = the commit in the run's metadata;
  - `vbench.stt`, `vbench.language`, `vbench.utterances`.
- No `gen_ai.evaluation.score.label`: there is no agreed pass mark for WER, and a made-up
  threshold would read as one.
- No parent span and no `gen_ai.response.id`: the score covers 20 transcriptions, not one
  GenAI call, so the commit is what ties it to the code that produced it.
- An `EvaluationSink` port in `application/evals.py` receives the scores; the OpenTelemetry
  adapter lives with the rest of the telemetry code. `vbench run` sends them at the end of a
  run when telemetry is on, and `vbench evals --input <results.json>` sends the scores in
  any saved results file, for example a release's, to a running collector.
- The dashboard reads the events from Loki: a time series of WER per provider and language,
  and a table of the latest WER per commit.

## Consequences

- WER sits on the same dashboard as time to first audio, per commit.
- The Python logs API is still published as `opentelemetry._logs`. A rename there means a
  change of imports in the telemetry adapter.
- Fake and replayed STT measure no WER, so a run on fakes sends no events and the two panels
  stay empty. The panels fill only from runs with a real STT provider or from a saved
  results file that has WER in it.
