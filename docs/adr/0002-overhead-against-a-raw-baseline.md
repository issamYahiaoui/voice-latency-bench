# 2. Overhead is measured against a raw baseline with identical providers

Status: accepted

## Context

Provider benchmarks already exist. The question here is what the harness adds.

## Decision

A raw baseline (`adapters/harnesses/raw.py`) calls the same providers with plain asyncio:
STT, then LLM, splitting the reply into sentences and sending each to TTS. Overhead for a
harness and language is its p50 (and p95) time to first audio minus the raw baseline's, in
the same run. Harnesses are plug-ins in a registry, imported only when selected, so each is
an optional extra (`pipecat`, `livekit`).

Each run uses a warm-up phase and at least 30 measured turns; p50 and p95 use linear
interpolation. Raw samples go into the results JSON beside the summaries.

## Consequences

A harness can come out faster than raw if it starts TTS earlier (for example on a shorter
text chunk than a sentence). That is a real difference in behaviour and is reported as is.
