## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `8dea309`; Linux x86_64, 4 CPUs; 2026-12-03T08:04:57.407496+00:00.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.2 / 100.3 | 200.5 / 200.5 | 501.0 / 501.1 | 702.0 / 702.1 | 702.0 / 702.1 | 50.8 / 50.8 |
| raw | ar | 100.2 / 100.3 | 200.5 / 200.6 | 501.0 / 501.1 | 702.0 / 702.1 | 702.0 / 702.1 | 50.8 / 50.9 |
| pipecat | en | 100.7 / 100.7 | 201.1 / 201.2 | 502.4 / 502.6 | 704.3 / 704.7 | 704.5 / 704.9 | 52.2 / 52.3 |
| pipecat | ar | 100.7 / 100.7 | 201.1 / 201.2 | 502.4 / 502.5 | 704.3 / 704.5 | 704.5 / 704.7 | 52.2 / 52.4 |
| livekit | en | 100.5 / 100.5 | 200.9 / 201.0 | 503.5 / 503.7 | 717.5 / 718.2 | 717.9 / 718.6 | 65.4 / 65.8 |
| livekit | ar | 100.5 / 100.5 | 200.9 / 201.0 | 503.5 / 503.7 | 717.6 / 718.0 | 717.9 / 718.3 | 65.4 / 65.7 |

## Harness overhead against the raw baseline (ms)

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| livekit | ar | +15.9 | +16.1 |
| livekit | en | +15.9 | +16.5 |
| pipecat | ar | +2.5 | +2.6 |
| pipecat | en | +2.5 | +2.9 |
