# 1. Timestamps at the port boundary, on a monotonic or a virtual clock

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
The STT port takes a finished utterance; streaming STT during speech came later as a second
port and a `stt_mode` ([ADR 6](0006-streaming-stt-during-speech.md)).

## Addendum: two clocks
### Context

The spec requires that a run with fakes yields identical results twice. Real time never
repeats exactly, so a run on a real clock cannot meet that, however fixed the fake delays.

### Decision

Two clock adapters behind the `Clock` port (strategy pattern):

- `VirtualClock`: time advances only when a fake sleeps. Harness code costs zero virtual
  time, so results are bit-for-bit identical and every stage equals the configured delays.
  Used by `examples/fake.yaml` and the determinism test.
- `MonotonicClock`: real time. Used by `make bench` with fakes that have fixed, known delays,
  so anything above the delays is the harness's own overhead (STANDARDS 4.13).

Metadata that varies between machines is pinned under the virtual clock.

### Consequences

The virtual clock cannot measure overhead and is never used for the headline numbers. It
proves that measurement, aggregation and reporting are deterministic.

### Limit of the virtual clock with concurrent harnesses

Pipecat and LiveKit Agents run the LLM and TTS concurrently. The virtual clock is a single
shared counter, so a stage there also absorbs the fake sleeps of tasks running beside it
(later LLM tokens, later TTS chunks). Their virtual-clock numbers repeat exactly but are
larger than raw's and are not overhead. Overhead is only ever read from monotonic runs.
