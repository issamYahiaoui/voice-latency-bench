# Roadmap

Finish the open part of M4, then work from `BACKLOG.md`, one item per session (STANDARDS 4.16).

- [x] M1 Domain, timing model, fakes, raw baseline adapter, CLI skeleton, CI
- [x] M2 Pipecat adapter with integration test
- [x] M3 LiveKit Agents adapter with integration test; harness overhead calculation
- [ ] M4 Corpus (English and Arabic), word error rate, results JSON and Markdown report
  - Done: WER, results JSON, Markdown report, FLEURS manifest (CC BY 4.0) and fetcher with a mocked test.
  - Done: committed lock format (`corpus/utterances.json` with SHA-256 per clip), drift check on fetch, offline `vbench corpus check` in CI, and the `Corpus lock` workflow that fetches on a GitHub runner and commits the lock.
  - Open: the `Corpus lock` workflow's first run must succeed and commit `corpus/utterances.json` (Hugging Face is blocked from the build sessions, so the fetcher is confirmed against the live API only there).
- [x] M5 Next.js results page; scheduled workflow
- [x] M6 Observability dashboard, README, logo and banner, ADRs
