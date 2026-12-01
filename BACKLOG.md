# Backlog

Ranked, top first. One item per session, delivered completely with tests and docs, then
ticked. New ideas go at the bottom.

- [ ] **Commit the fetched FLEURS lock file and a first real-provider run.** Reason: the corpus fetcher could not reach Hugging Face from the build session, so the selection is a rule, not yet a verified list. Check: `corpus/utterances.lock.json` lists 20 `en` and 20 `ar` rows with licence, `vbench run --config bench/openai.yaml` produces a results JSON with WER rows, and the README shows them.
- [ ] **Streaming STT during speech.** Reason: v1 hands STT a finished utterance, so harnesses that overlap STT with speech get no credit. Check: a `StreamingSpeechToText` port fed in 20 ms real-time chunks, fakes and all three harnesses support it, and a test shows `stt_final` measured from end of speech.
- [ ] **Interruption (barge-in) latency.** Reason: time to stop speaking when the user talks over the agent matters as much as time to first audio. Check: a new `stop_audio` stage, measured for all three harnesses against fakes, in the report and the page.
- [ ] **Second real provider combination (Deepgram STT, Cartesia or ElevenLabs TTS).** Reason: one OpenAI-compatible combination does not show whether overhead depends on the provider. Check: adapters with mock-HTTP integration tests and a documented config, skipped in CI without keys.
- [ ] **Results history on the site.** Reason: the page shows only the latest release. Check: each release appends its summary to `results/history.json`, and the page shows time to first audio per harness over releases.
- [ ] **Per-harness CPU and memory per turn.** Reason: overhead in milliseconds hides the CPU cost that limits concurrent calls. Check: `resource`-based CPU time and peak RSS per harness in results JSON, the report and the page.
- [ ] **Concurrency sweep.** Reason: harness overhead may grow with concurrent sessions. Check: `concurrency: [1, 4, 16]` in config, p50/p95 per level, a test with fakes showing the run completes and is reported per level.
- [ ] **Point providers at `llm-replay-proxy` (contract C4) for recorded real traffic.** Reason: replaying recorded provider responses gives real-shaped streams without spending tokens. Check: a documented config with base URL pointing at the proxy and an integration test against a recorded cassette.
- [ ] **Export runs as OpenTelemetry `gen_ai.evaluation.result` events for WER.** Reason: STANDARDS 4.7 asks for eval scores in Grafana beside latency. Check: WER results emitted as events with the git commit, a dashboard panel shows them.
- [ ] **More languages (French, Spanish) through the same manifest rule.** Reason: Arabic versus English is one comparison; the WER normaliser should be shown to generalise. Check: two more FLEURS configs in the manifest, normaliser tests per language, rows in the report.
