## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `3d53c11`; Linux x86_64, 4 CPUs; 2026-12-03T08:42:42.858622+00:00.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.2 / 100.3 | 200.5 / 200.5 | 501.0 / 501.0 | 702.0 / 702.1 | 702.0 / 702.1 | 50.7 / 50.8 |
| raw | ar | 100.2 / 100.3 | 200.5 / 200.5 | 501.0 / 501.1 | 701.9 / 702.1 | 702.0 / 702.1 | 50.7 / 50.8 |
| pipecat | en | 100.6 / 100.6 | 201.0 / 201.1 | 502.1 / 502.2 | 703.7 / 704.4 | 703.9 / 704.6 | 52.0 / 52.1 |
| pipecat | ar | 100.6 / 100.6 | 201.0 / 201.0 | 502.1 / 502.2 | 703.7 / 704.6 | 703.9 / 704.8 | 51.9 / 52.0 |
| livekit | en | 100.4 / 100.5 | 200.8 / 200.9 | 503.0 / 503.1 | 716.3 / 716.7 | 716.6 / 716.9 | 64.5 / 64.9 |
| livekit | ar | 100.4 / 100.5 | 200.9 / 200.9 | 503.1 / 503.2 | 716.5 / 717.0 | 716.8 / 717.3 | 64.6 / 65.1 |

## Harness overhead against the raw baseline (ms)

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| livekit | ar | +14.8 | +15.2 |
| livekit | en | +14.6 | +14.9 |
| pipecat | ar | +1.9 | +2.6 |
| pipecat | en | +1.9 | +2.5 |
