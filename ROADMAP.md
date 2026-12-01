# Roadmap

Finish the open part of M4, then work from `BACKLOG.md`, one item per session (STANDARDS 4.16).

- [x] M1 Domain, timing model, fakes, raw baseline adapter, CLI skeleton, CI
- [x] M2 Pipecat adapter with integration test
- [x] M3 LiveKit Agents adapter with integration test; harness overhead calculation
- [ ] M4 Corpus (English and Arabic), word error rate, results JSON and Markdown report
  - Done: WER, results JSON, Markdown report, FLEURS manifest (CC BY 4.0) and fetcher with a mocked test.
  - Open: run `vbench corpus fetch` where Hugging Face is reachable (it was blocked in the build session), commit the resulting utterance list, and confirm the fetcher against the live API.
- [x] M5 Next.js results page; scheduled workflow
- [x] M6 Observability dashboard, README, logo and banner, ADRs
