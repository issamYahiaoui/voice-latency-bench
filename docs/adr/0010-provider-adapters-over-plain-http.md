# 10. Deepgram and Cartesia adapters over plain HTTP

Status: accepted

## Context

With one real combination, all on one OpenAI-compatible API, the bench could not show
whether harness overhead depends on the provider: a harness may add more glue around a
provider that answers in one block than around one that streams. A second combination with
different wire behaviour answers that. Deepgram's pre-recorded STT returns the whole
transcript in one JSON response, and Cartesia's TTS streams raw PCM over a chunked HTTP
response.

Both providers ship Python SDKs, but the bench uses one endpoint of each, and every adapter
already sits behind a port that takes PCM in and yields text or PCM out.

## Decision

- `providers.kind: deepgram-cartesia` wires Deepgram STT (`POST /v1/listen`, WAV body,
  `nova-3` by default), the OpenAI-compatible LLM and Cartesia TTS (`POST /tts/bytes`, raw
  `pcm_s16le` at 24 kHz, `sonic-3.5` by default). The config is `bench/deepgram-cartesia.yaml`.
- Both adapters call the endpoint with `httpx`, already a runtime dependency, and validate
  the Deepgram response with Pydantic. The Cartesia request pins its API version header.
- Keys, base URLs and the Cartesia voice ID come from the environment, like the OpenAI
  ones, so either provider can be pointed at a gateway or a recording proxy. A missing key
  stops the run before any request, naming the variable.
- Integration tests answer from mock HTTP transports that speak each wire format, and run
  one turn of this combination through all three harnesses, so CI needs no keys. The weekly
  workflow runs each real combination only when its secrets are set.

## Consequences

- No new runtime dependencies, and the requests the bench sends are visible in two short
  files.
- When a provider changes its API, the SDK would follow and these adapters will not: the
  mock tests pin the wire format we wrote against, and the weekly run is what catches drift.
- Deepgram's pre-recorded endpoint sends no partials, so STT first partial equals STT final
  in this combination. Streaming STT (`stt_mode: streaming`) remains fakes-only until a
  streaming provider adapter exists.
