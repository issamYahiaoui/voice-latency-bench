## [0.12.1](https://github.com/issamYahiaoui/voice-latency-bench/compare/v0.12.0...v0.12.1) (2026-12-16)


### Bug Fixes

* **web:** derive smoke-test row counts from the benchmarked languages ([5cae007](https://github.com/issamYahiaoui/voice-latency-bench/commit/5cae007dac42675f2f695292857484439265aeaf))

# [0.12.0](https://github.com/issamYahiaoui/voice-latency-bench/compare/v0.11.0...v0.12.0) (2026-12-15)


### Features

* benchmark French and Spanish alongside English and Arabic ([9eaa9bf](https://github.com/issamYahiaoui/voice-latency-bench/commit/9eaa9bf0490982c969c9c6fe77ac06d83cd7a722))

# [0.11.0](https://github.com/issamYahiaoui/voice-latency-bench/compare/v0.10.0...v0.11.0) (2026-12-14)


### Features

* send word error rates as gen_ai.evaluation.result events ([c16600f](https://github.com/issamYahiaoui/voice-latency-bench/commit/c16600f257406c182595ddbeb9fbd5a0d85b6efe))
* show word error rate per provider, language and commit in Grafana ([234ebe1](https://github.com/issamYahiaoui/voice-latency-bench/commit/234ebe1a5f8cd9f4e555c7825d59841a0b705e8b))

# [0.10.0](https://github.com/issamYahiaoui/voice-latency-bench/compare/v0.9.0...v0.10.0) (2026-12-13)


### Features

* replay providers that send the LLM stage to a record and replay proxy ([bcf17d3](https://github.com/issamYahiaoui/voice-latency-bench/commit/bcf17d3b5da9dadabbd46ab6863c4463edc82533))

# [0.9.0](https://github.com/issamYahiaoui/voice-latency-bench/compare/v0.8.0...v0.9.0) (2026-12-10)


### Bug Fixes

* **web:** shorten the concurrency table title so it fits a phone ([311c46b](https://github.com/issamYahiaoui/voice-latency-bench/commit/311c46b515de96c318e2b1f4ff63f61902632061))


### Features

* add time to first audio under concurrency to By the numbers ([778ab74](https://github.com/issamYahiaoui/voice-latency-bench/commit/778ab74cb6ea484083c2e48de07b9817b7edf65a))
* **ops:** add a first audio p95 panel by concurrent sessions ([05a0cba](https://github.com/issamYahiaoui/voice-latency-bench/commit/05a0cba0ff48044a0b56956f867f762ff7f181f0))
* run each harness at several concurrency levels ([55ab9fa](https://github.com/issamYahiaoui/voice-latency-bench/commit/55ab9faf9af6043b29a97b43f8935d5b5fe5f9ad))
* **web:** show time to first audio under concurrency on the results page ([0cdde51](https://github.com/issamYahiaoui/voice-latency-bench/commit/0cdde511e9fcda08e3f0d9068394fe16a7fbab1c))

# [0.8.0](https://github.com/issamYahiaoui/voice-latency-bench/compare/v0.7.0...v0.8.0) (2026-12-09)


### Features

* add a resource meter port with a getrusage adapter ([6ca9caa](https://github.com/issamYahiaoui/voice-latency-bench/commit/6ca9caaad639c17f5233d8311b4a59ec2322f291))
* report CPU time and peak memory per turn for each harness ([8c10273](https://github.com/issamYahiaoui/voice-latency-bench/commit/8c10273ba34fdf923811b4d910798092ba244363)), closes [hi#water](https://github.com/hi/issues/water)
* **web:** show CPU and memory per harness on the results page ([3793d83](https://github.com/issamYahiaoui/voice-latency-bench/commit/3793d83310a18182bd741df7cc879491205b2508))

# [0.7.0](https://github.com/issamYahiaoui/voice-latency-bench/compare/v0.6.0...v0.7.0) (2026-12-08)


### Bug Fixes

* **web:** name the site Stopwatch in the header and page titles ([2341d19](https://github.com/issamYahiaoui/voice-latency-bench/commit/2341d192a447c95164b850b53b8f93cf7d984631))


### Features

* add vbench history to keep a summary of each release's results ([d5ec306](https://github.com/issamYahiaoui/voice-latency-bench/commit/d5ec3060fe14010d66a378c0ab126936c84f9195))
* **web:** chart time to first audio per harness over releases ([5995ff3](https://github.com/issamYahiaoui/voice-latency-bench/commit/5995ff3a54cd4472a10a580bef3567d3b357852e))

# [0.6.0](https://github.com/issamYahiaoui/voice-latency-bench/compare/v0.5.1...v0.6.0) (2026-12-07)


### Features

* add Deepgram STT and Cartesia TTS adapters over HTTP ([c2f45c3](https://github.com/issamYahiaoui/voice-latency-bench/commit/c2f45c354b6dade507e96e6e50ffa49a30c7d0b2))
* add the deepgram-cartesia provider combination ([d14d87c](https://github.com/issamYahiaoui/voice-latency-bench/commit/d14d87c1e9edfe3b7eac032c4725f53784bf5455))

## [0.5.1](https://github.com/issamYahiaoui/voice-latency-bench/compare/v0.5.0...v0.5.1) (2026-12-06)


### Bug Fixes

* take the shared stylesheet with the violet accent ([3d99abd](https://github.com/issamYahiaoui/voice-latency-bench/commit/3d99abda009c8b212ee07c449fb6fb2add366235))

# [0.5.0](https://github.com/issamYahiaoui/voice-latency-bench/compare/v0.4.0...v0.5.0) (2026-12-04)


### Bug Fixes

* **web:** refresh the shared stylesheet with stronger chip borders and a select arrow ([f605cca](https://github.com/issamYahiaoui/voice-latency-bench/commit/f605cca6cb29f452a16302ce7d6581042939e46d))


### Features

* measure the time to stop audio after a barge-in in every harness ([afcb815](https://github.com/issamYahiaoui/voice-latency-bench/commit/afcb815593e688ba3b2c036ba35a9cd177884c0d))
* **ops:** add a dashboard panel for the time to stop audio after a barge-in ([781c50e](https://github.com/issamYahiaoui/voice-latency-bench/commit/781c50ea30b8546a265657a645bd70cf3507e78c))
* **web:** show the time to stop on a barge-in per harness and language ([832d500](https://github.com/issamYahiaoui/voice-latency-bench/commit/832d500e38302345438e60b96345f0d1def2172d))

# [0.4.0](https://github.com/issamYahiaoui/voice-latency-bench/compare/v0.3.0...v0.4.0) (2026-12-03)


### Features

* **web:** icon theme switch and header order: brand, All projects, GitHub, theme ([110e117](https://github.com/issamYahiaoui/voice-latency-bench/commit/110e117c59a9fefc446f7102550fd728f4505057))
* **web:** results, playground and 404 on the shared blocks with measured spacing ([cca0f0d](https://github.com/issamYahiaoui/voice-latency-bench/commit/cca0f0da4b632b956d768c82eb37f7870ec50e75))
* **web:** shared blocks for code, JSON trees and sortable data tables ([57e4e01](https://github.com/issamYahiaoui/voice-latency-bench/commit/57e4e01023f99d95844d3288fe848cadd907b5c6))

# [0.3.0](https://github.com/issamYahiaoui/voice-latency-bench/compare/v0.2.0...v0.3.0) (2026-12-03)


### Features

* **web:** site header with a remembered theme switch, dark by default, and a 404 page ([c9649a3](https://github.com/issamYahiaoui/voice-latency-bench/commit/c9649a34aa8f47c8b898c5c6c34ef5738385ca0a))

# [0.2.0](https://github.com/issamYahiaoui/voice-latency-bench/compare/v0.1.0...v0.2.0) (2026-12-03)


### Features

* **playground:** run one raw turn against fakes from JSON delays ([2afcf46](https://github.com/issamYahiaoui/voice-latency-bench/commit/2afcf4655d99980b2b6d6a7e80ddc6d840d29f11))
* **web:** playground page that runs vbench in the browser with Pyodide ([5ebf797](https://github.com/issamYahiaoui/voice-latency-bench/commit/5ebf7970955f5b6b4e073d7505759abf3a6a5d03))

# [0.1.0](https://github.com/issamYahiaoui/voice-latency-bench/compare/v0.0.0...v0.1.0) (2026-12-02)


### Bug Fixes

* **corpus:** convert FLEURS float WAV to mono 16-bit PCM ([3d2e0b1](https://github.com/issamYahiaoui/voice-latency-bench/commit/3d2e0b184e51b84c2717d0cfa75fc47f71793fb5))
* **corpus:** read FLEURS tsv and audio archive from the Hub; the viewer API answers 422 ([ad3c3f9](https://github.com/issamYahiaoui/voice-latency-bench/commit/ad3c3f9312e362370c4317e6fe0fb675f03f7e4c))


### Features

* **corpus:** committed lock file with audio hashes, drift check and offline check ([07ed2b1](https://github.com/issamYahiaoui/voice-latency-bench/commit/07ed2b19dd1d3aafbd8dc42e06aad7e77a871512))
* domain timing model, ports, fakes, raw baseline and vbench CLI ([4ee6dc2](https://github.com/issamYahiaoui/voice-latency-bench/commit/4ee6dc2540fac06434f1aead533520f715f9fe9c))
* FLEURS corpus manifest and fetcher, per-stage Grafana dashboard ([5132524](https://github.com/issamYahiaoui/voice-latency-bench/commit/5132524ba8bd5c84206e0c202574fb88c127552a))
* **harnesses:** stream STT during speech through Pipecat and LiveKit Agents ([91988c3](https://github.com/issamYahiaoui/voice-latency-bench/commit/91988c3d529e858fa513bc2504b427eccb80537c))
* LiveKit Agents harness adapter with integration test; overhead against raw ([51b15a6](https://github.com/issamYahiaoui/voice-latency-bench/commit/51b15a6ca068d59665a028c5e419b3794e73c0cb))
* OpenTelemetry metrics, JSON turn logs and raw baseline spans ([50d48f0](https://github.com/issamYahiaoui/voice-latency-bench/commit/50d48f06e7afb0b73ba379472c364bcc93852bec))
* Pipecat harness adapter with integration test against fakes ([dd62e40](https://github.com/issamYahiaoui/voice-latency-bench/commit/dd62e40e678cd030809ca0b0fd1412c0c09a1f32))
* **raw:** stt_mode streaming in config, results metadata and report ([3e6b300](https://github.com/issamYahiaoui/voice-latency-bench/commit/3e6b30075822dd2959de5198f9fb0394efa56e96))
* **stt:** streaming STT port fed in real time, with a fake ([1e29136](https://github.com/issamYahiaoui/voice-latency-bench/commit/1e29136fa708d91a85d18b2117583167a305ab67))
* **web:** results page with sortable table, stage bars, overhead view and language filter ([d9939fe](https://github.com/issamYahiaoui/voice-latency-bench/commit/d9939fef8d395689d8cfd61c1bd859ab1e384e05))
* **web:** show the run's STT mode ([982ec84](https://github.com/issamYahiaoui/voice-latency-bench/commit/982ec84e78f8fd7fc3340ae79a10c4ed8de1be86))

# Changelog

All notable changes are recorded here by semantic-release from conventional commits.
Versions stay below 1.0.0 until the public API is stable.
