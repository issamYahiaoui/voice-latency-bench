## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `4305b5c`; Linux x86_64, 4 CPUs; 2026-12-02T08:00:46.799254+00:00.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.4 / 100.4 | 200.8 / 200.9 | 501.4 / 501.5 | 703.0 / 703.5 | 703.0 / 703.5 | 51.2 / 51.5 |
| raw | ar | 100.4 / 100.5 | 200.8 / 200.9 | 501.4 / 501.6 | 703.0 / 703.5 | 703.0 / 703.5 | 51.3 / 51.6 |
| pipecat | en | 100.8 / 101.1 | 201.5 / 202.0 | 503.0 / 503.6 | 705.9 / 707.1 | 706.2 / 707.4 | 52.8 / 53.9 |
| pipecat | ar | 100.8 / 101.2 | 201.5 / 202.9 | 503.0 / 505.5 | 706.0 / 709.4 | 706.2 / 709.6 | 53.1 / 56.2 |
| livekit | en | 100.6 / 100.8 | 201.2 / 201.6 | 504.4 / 506.4 | 719.2 / 721.8 | 719.5 / 722.2 | 66.7 / 68.8 |
| livekit | ar | 100.6 / 100.8 | 201.2 / 201.4 | 504.0 / 505.0 | 718.9 / 721.1 | 719.2 / 722.5 | 66.1 / 68.5 |

## Harness overhead against the raw baseline (ms)

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| livekit | ar | +16.2 | +19.0 |
| livekit | en | +16.5 | +18.8 |
| pipecat | ar | +3.3 | +6.1 |
| pipecat | en | +3.2 | +3.9 |
