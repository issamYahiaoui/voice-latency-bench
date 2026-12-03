## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `46a9897`; Linux x86_64, 4 CPUs; 2026-12-03T09:31:36.249488+00:00.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.3 / 100.3 | 200.5 / 200.6 | 501.1 / 501.1 | 702.2 / 702.5 | 702.2 / 702.5 | 50.9 / 51.1 |
| raw | ar | 100.3 / 100.3 | 200.5 / 200.6 | 501.1 / 501.1 | 702.2 / 702.4 | 702.2 / 702.4 | 50.8 / 51.1 |
| pipecat | en | 100.7 / 100.8 | 201.1 / 201.2 | 502.4 / 502.6 | 704.4 / 705.4 | 704.6 / 705.6 | 52.3 / 52.9 |
| pipecat | ar | 100.7 / 100.8 | 201.2 / 201.3 | 502.5 / 502.6 | 704.6 / 705.2 | 704.8 / 705.4 | 52.3 / 52.7 |
| livekit | en | 100.5 / 100.5 | 200.9 / 201.0 | 503.5 / 503.6 | 717.7 / 718.1 | 718.0 / 718.4 | 65.5 / 66.0 |
| livekit | ar | 100.5 / 100.5 | 200.8 / 201.0 | 503.4 / 503.7 | 717.5 / 718.2 | 717.8 / 718.5 | 65.3 / 65.9 |

## Harness overhead against the raw baseline (ms)

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| livekit | ar | +15.6 | +16.1 |
| livekit | en | +15.8 | +15.9 |
| pipecat | ar | +2.6 | +3.0 |
| pipecat | en | +2.4 | +3.1 |
