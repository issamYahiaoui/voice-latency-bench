## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `4bbef49`; Linux x86_64, 4 CPUs; 2026-12-01T12:33:55.381462+00:00.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.3 / 100.5 | 200.6 / 200.9 | 501.2 / 501.7 | 702.7 / 703.8 | 702.7 / 703.8 | 51.1 / 52.2 |
| raw | ar | 100.3 / 100.4 | 200.6 / 200.7 | 501.1 / 501.4 | 702.3 / 703.1 | 702.3 / 703.1 | 51.0 / 51.5 |
| pipecat | en | 100.7 / 100.9 | 201.2 / 201.4 | 502.5 / 502.9 | 705.0 / 706.2 | 705.2 / 706.5 | 52.6 / 53.5 |
| pipecat | ar | 100.7 / 101.1 | 201.2 / 201.6 | 502.5 / 503.1 | 705.0 / 705.9 | 705.2 / 706.1 | 52.5 / 53.2 |
| livekit | en | 100.5 / 100.9 | 201.1 / 201.6 | 503.8 / 506.3 | 718.8 / 721.6 | 719.1 / 721.9 | 66.4 / 69.1 |
| livekit | ar | 100.5 / 100.9 | 201.1 / 201.7 | 503.9 / 505.7 | 718.8 / 720.9 | 719.1 / 721.2 | 66.2 / 68.3 |

## Harness overhead against the raw baseline (ms)

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| livekit | ar | +16.8 | +18.1 |
| livekit | en | +16.4 | +18.1 |
| pipecat | ar | +2.9 | +3.0 |
| pipecat | en | +2.5 | +2.7 |
