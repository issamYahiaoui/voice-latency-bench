# 6. Streaming STT during speech, timed from end of speech

Status: accepted

## Context

v1 hands the STT a finished utterance (ADR 1). Real voice agents stream audio to the STT
while the user talks, so the final transcript arrives an endpointing delay after speech
ends, not a full transcription after it. A harness that overlaps STT with speech got no
credit for it.

## Decision

- A second STT port, `StreamingSpeechToText.transcribe_stream(audio, sample_rate,
  language)`, takes an async iterator of PCM chunks and yields partials at any time and one
  final after the audio ends. `Providers.stt` is either port; `stt_mode: batch | streaming`
  in `bench.yaml` picks which, and is recorded in the results metadata.
- The user's side is `application/speech.py`: `speak()` releases the clip in 20 ms chunks at
  real-time pace on the bench clock, against a deadline from the first chunk so sleep
  overshoot does not accumulate. Every harness gets the same chunks from it.
- t0 stays end of user speech: the instant the last chunk is handed to the harness.
  `TurnRecorder` now accepts marks before `start()`, so a partial heard mid-utterance is a
  negative time. `stt_final` is therefore the endpointing latency plus harness time.
- Each harness uses its framework's streaming path: raw passes the chunk iterator straight
  to the port; Pipecat gets an `STTService` that sends each audio frame to the port and
  pushes transcripts from its own task, finalizing on `VADUserStoppedSpeakingFrame` like its
  websocket services; LiveKit's `RecognizeStream` forwards frames as the session pushes them
  and ends the audio on `commit_user_turn()`'s flush.
- `FakeStreamingSTT` gives one partial after `stt_first_partial_ms` of audio and the final
  `stt_final_ms` after the audio ends, so the fake's delays mean the same thing in both modes.

## Consequences

- Under the virtual clock `stt_final` equals the fake's delay in every harness, whatever the
  utterance length; the integration tests check this. Pipecat's and LiveKit's partials land
  a few chunks later than raw's there, because each queue hop lets the speaker release
  another chunk; only monotonic runs measure that delay.
- A streaming turn takes at least the utterance's length in real time on the monotonic
  clock, so a streaming `make bench` run is slower than a batch one.
- The OpenAI-compatible STT stays batch: streaming mode is rejected at config validation for
  `openai` providers until a streaming provider adapter exists.
