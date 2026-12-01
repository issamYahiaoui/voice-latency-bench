# 1. Timestamps are taken at the port boundary

Status: accepted

## Context

Harness overhead is the difference between two small numbers. If each harness adapter took
its own timestamps in its own place, the comparison would measure where the timestamps were
taken, not the harness.

## Decision

`VoicePipeline.run(utterance) -> TurnTimings` is the port. Every harness adapter wraps its
STT, LLM and TTS providers with the same instrumented wrappers (`application/instrumented.py`,
an adapter pattern) and marks first audio where audio leaves the harness for its output.
The clock is a port: `MonotonicClock` uses `time.perf_counter_ns`.

| Stage | Where the timestamp is taken |
|---|---|
| t0 | Start of the turn: the finished utterance is handed to the harness (end of user speech) |
| `stt_first_partial` | First transcript (partial or final) leaves the STT port |
| `stt_final` | Final transcript leaves the STT port |
| `llm_request` | The harness calls the LLM port |
| `llm_first_token` | First non-empty text delta leaves the LLM port |
| `tts_request` | The harness calls the TTS port |
| `tts_first_byte` | First non-empty audio chunk leaves the TTS port |
| `first_audio` | First audio frame reaches the harness's output (raw: the sink; Pipecat: the last processor; LiveKit: `AudioOutput.capture_frame`) |

`glue = first_audio - (stt_final + llm wait + tts wait)`: time to first audio not spent
waiting on a provider. It includes waiting for the first complete sentence before TTS.

## Consequences

The only code that differs between harnesses is the glue, which is what we want to measure.
The STT port takes a finished utterance, so streaming STT during speech is out of scope for
v1 (see BACKLOG).
