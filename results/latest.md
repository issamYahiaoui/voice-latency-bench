## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `34e627e`; Linux x86_64, 2 CPUs; 2026-12-02T08:16:28.497927+00:00.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.3 / 100.3 | 200.6 / 200.6 | 501.1 / 501.2 | 702.3 / 702.5 | 702.3 / 702.5 | 50.9 / 51.2 |
| raw | ar | 100.3 / 100.3 | 200.5 / 200.6 | 501.0 / 501.1 | 702.2 / 702.5 | 702.2 / 702.6 | 50.9 / 51.2 |
| pipecat | en | 100.7 / 100.8 | 201.2 / 201.3 | 502.5 / 502.6 | 705.4 / 705.9 | 705.6 / 706.1 | 52.8 / 53.1 |
| pipecat | ar | 100.7 / 100.9 | 201.2 / 201.4 | 502.6 / 502.6 | 705.5 / 706.0 | 705.7 / 706.2 | 52.9 / 53.2 |
| livekit | en | 100.5 / 100.6 | 201.0 / 201.0 | 503.6 / 503.7 | 718.4 / 718.9 | 718.7 / 719.2 | 66.3 / 66.7 |
| livekit | ar | 100.5 / 100.6 | 200.9 / 201.0 | 503.5 / 503.7 | 718.2 / 718.6 | 718.5 / 718.9 | 66.0 / 66.5 |

## Harness overhead against the raw baseline (ms)

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| livekit | ar | +16.3 | +16.3 |
| livekit | en | +16.4 | +16.7 |
| pipecat | ar | +3.5 | +3.7 |
| pipecat | en | +3.4 | +3.6 |
