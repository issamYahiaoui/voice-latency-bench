# Roadmap

All milestones are done. Work from `BACKLOG.md`, one item per session (STANDARDS 4.16).

- [x] M1 Domain, timing model, fakes, raw baseline adapter, CLI skeleton, CI
- [x] M2 Pipecat adapter with integration test
- [x] M3 LiveKit Agents adapter with integration test; harness overhead calculation
- [x] M4 Corpus (English and Arabic), word error rate, results JSON and Markdown report
  - Done: WER, results JSON, Markdown report, FLEURS manifest (CC BY 4.0) and fetcher with a mocked test.
  - Done: committed lock `corpus/utterances.json` (40 utterances, SHA-256 per clip), fetched from the live Hub files by the `Corpus lock` workflow; drift check on fetch and offline `vbench corpus check` in CI.
- [x] M5 Next.js results page; scheduled workflow
- [x] M6 Observability dashboard, README, logo and banner, ADRs
