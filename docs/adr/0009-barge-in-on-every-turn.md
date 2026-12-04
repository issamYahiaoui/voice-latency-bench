# 9. A barge-in on every turn, signalled through each harness's own interruption path

Status: accepted

## Context

Time to first audio says how fast an agent starts talking. When the user talks over it,
what they notice is how long it keeps talking: the harness has to cancel the LLM and TTS
work in flight and drop the audio it already queued. That cost is the harness's, like the
glue before first audio, and the bench did not measure it.

## Decision

- Two stages close every turn: `barge_in`, when the user starts talking over the reply, and
  `stop_audio`, when the harness has stopped handing the reply's audio to its output. The
  reported number is `stop_audio - barge_in`, per harness and language, as `stop` in the
  results (schema version 2), a table in the Markdown report and a section on the page.
- The user's side is `application/barge_in.py`: `talk_over()` waits for the reply's first
  audio, then `barge_in_after_ms` (default 100 ms, set in `bench.yaml`) on the bench clock.
  The default lands inside the first sentence's audio with the benchmark fakes.
- Each harness is told the way a real app would tell it, and the stop is taken where its
  output would go quiet:
  - raw: the reply task is cancelled; the stop is marked once the cancellation has gone
    through.
  - Pipecat: a `ProposedUserStartedSpeakingFrame`, as a speech service with its own turn
    detection sends it. The user aggregator opens a user turn and broadcasts an
    `InterruptionFrame`; the stop is marked when that frame reaches the last processor,
    where an output transport drops its queued audio. That user turn stays open until a
    transcript arrives, so the next utterance completes it.
  - LiveKit Agents: `AgentSession.interrupt(force=True)`, the call a push-to-talk app makes.
    `force`, because interruption detection stays off. The stop is marked at
    `AudioOutput.clear_buffer`.
- Audio that still reaches the output after the stop moves the stop to that frame, so a
  harness that keeps leaking audio is not credited with the earlier clear.
- A reply that ends before the barge-in fails the run (`ReplyEndedError`) instead of
  reporting a stop of nothing.

## Consequences

- Detection is not measured: no VAD or interruption model listens for the user, as in the
  rest of the bench. The number is the harness's reaction once it knows.
- Every turn is interrupted, so a reply is never played to the end. Earlier stages are
  unchanged, because the barge-in comes after first audio.
- On the virtual clock the stop includes fake provider waits of tasks still running beside
  the reply, as other virtual timings do; the report says so. The monotonic `make bench` run
  is the measurement.
- Results with schema version 1 no longer load in the page; `make bench` writes version 2.
