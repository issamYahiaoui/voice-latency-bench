# Spec: voice-latency-bench

Read `STANDARDS.md` first; it applies to everything here.

## `voice-latency-bench` — ⏱️ Stopwatch

**Pitch.** How much latency does your voice agent framework add, and how do Arabic and English compare?

**Why it exists.** Existing benchmarks rank providers, one stage at a time, in English. None
runs the same providers through LiveKit Agents, Pipecat and raw calls to measure harness
overhead, and none covers Arabic.

**Stack.** Python CLI, Next.js results page.

**Scope.**
- CLI: `vbench run --config bench.yaml`, `vbench report`.
- Port `VoicePipeline.run(utterance) -> TurnTimings`: STT first partial, STT final, LLM first token, TTS first byte, time to first audio.
- Adapters: LiveKit Agents, Pipecat, and a raw baseline calling providers directly. Same providers across all three, so the difference is the harness.
- Fake STT, LLM and TTS with configurable latency for deterministic tests.
- Corpus: about 20 short utterances each in English and Arabic from a permissively licensed public dataset (record the license). Word error rate per STT provider.
- Output: versioned results JSON and a Markdown table; p50 and p95 over N runs.
- Next.js page: sortable table, per-stage breakdown bars, harness overhead view, language filter.
- Weekly GitHub Action that runs the real matrix only when provider secrets exist.
- Observability per 4.7, with a per-stage latency dashboard.

**Out of scope.** Telephony, live microphone demo, audio quality scoring, a provider leaderboard.

**Acceptance.**
- A run with fakes yields identical results twice.
- Timings use a monotonic clock at the port boundary; the README states where each timestamp is taken.
- Each adapter has an integration test against fakes.
- One real provider combination is documented and runnable with keys.

**Milestones**
- [ ] M1 Domain, timing model, fakes, raw baseline adapter, CLI skeleton, CI
- [ ] M2 Pipecat adapter with integration test
- [ ] M3 LiveKit Agents adapter with integration test; harness overhead calculation
- [ ] M4 Corpus (English and Arabic), word error rate, results JSON and Markdown report
- [ ] M5 Next.js results page; scheduled workflow
- [ ] M6 Observability dashboard, README, logo and banner, ADRs
