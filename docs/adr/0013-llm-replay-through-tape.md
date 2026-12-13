# 13. LLM streams replayed through Tape

Status: accepted

## Context

The fake LLM yields one word every few milliseconds, and the mock-HTTP tests answer with two
or three tidy chunks. A real provider streams differently: a role-only first chunk, a gap
before the first token, tokens split mid-word, a final chunk with only `finish_reason`, then
`[DONE]`. Harness glue that buffers or re-parses a stream reacts to that shape, so overhead
measured against the fakes alone can miss it. Running a real provider for every check costs
a key and tokens, and its timing changes from run to run.

[Tape](https://github.com/issamYahiaoui/llm-replay-proxy) is an HTTP proxy that records
OpenAI-compatible traffic once and replays it with the same chunk boundaries and, with
`--timing original`, the same delays. Any client that takes a base URL can use it.

## Decision

- `providers.kind: replay` builds fake STT and TTS and the existing OpenAI-compatible LLM
  adapter pointed at `llm_base_url` (default `http://127.0.0.1:8787/v1`). No new adapter and
  no new dependency: Tape speaks the provider's wire format.
- The key is optional. Without `VBENCH_OPENAI_API_KEY` the client sends a placeholder, which
  a replaying proxy ignores; with it, a proxy in `record` or `record-missing` mode forwards
  it upstream and scrubs it from the tape. The same config therefore records and replays.
- Replay needs the monotonic clock: the proxy answers over HTTP in real time, which the
  virtual clock cannot drive. The config is rejected otherwise.
- Only the LLM is replayed. Tape matches a request by its JSON body; the OpenAI STT upload
  is multipart with a random boundary, so it would never match, and TTS returns one PCM body
  rather than an event stream.
- `examples/tapes/` holds one tape in Tape's file format, written by hand in the chunk shape
  of OpenAI's chat completions stream. It is a fixture, not a recording, and the README says
  so. Every harness sends the same request each turn (the fake STT always returns the same
  transcript, and each harness starts a turn from a fresh chat context), so one tape
  answers every turn of every harness.
- Tests: an integration test serves the tape from a mock transport and checks that all three
  harnesses send exactly the taped request body, turn after turn. An end-to-end test runs
  `vbench run` against a real Tape proxy and reads its `/__tape/report` to check that every
  request matched. CI starts Tape with its GitHub Action (release binary, verified against
  the release checksums) and sets `VBENCH_REQUIRE_TAPE=1`, so the test cannot silently skip.

## Consequences

- Contributors can record their own provider once and compare harnesses against that
  stream offline, repeatably, with no tokens spent after the first run.
- The bundled fixture shows the mechanism, not a provider's real timing. Numbers measured
  with it are not provider latency, and the README does not report them as such.
- CI depends on Tape's GitHub Action, pinned to a release tag. A new Tape tape format would
  need the fixture rewritten.
