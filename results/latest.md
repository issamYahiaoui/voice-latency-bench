## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `f605cca`; Linux x86_64, 4 CPUs; 2026-12-04T07:50:22.528004+00:00.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.4 / 100.5 | 200.8 / 201.0 | 501.6 / 502.3 | 703.5 / 704.7 | 703.5 / 704.8 | 51.6 / 51.9 |
| raw | ar | 100.4 / 100.5 | 200.9 / 201.1 | 501.6 / 502.0 | 703.7 / 705.4 | 703.7 / 705.4 | 51.6 / 52.1 |
| pipecat | en | 101.0 / 101.9 | 201.7 / 202.6 | 503.2 / 504.2 | 707.0 / 721.8 | 707.3 / 722.2 | 53.6 / 68.2 |
| pipecat | ar | 100.9 / 101.3 | 201.6 / 202.1 | 503.3 / 504.2 | 706.9 / 708.2 | 707.2 / 708.4 | 53.6 / 54.5 |
| livekit | en | 100.7 / 100.9 | 201.3 / 201.7 | 504.8 / 506.5 | 720.5 / 722.6 | 720.8 / 723.0 | 67.7 / 69.6 |
| livekit | ar | 100.7 / 100.9 | 201.3 / 201.7 | 504.7 / 507.9 | 720.7 / 724.5 | 721.1 / 724.9 | 67.8 / 71.1 |

## Time to stop audio after a barge-in (ms)

The user talks over each reply 100 ms after its first audio; this is the time from then until the harness has stopped handing the reply's audio to its output.

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| raw | en | 0.1 | 0.2 |
| raw | ar | 0.1 | 0.2 |
| pipecat | en | 1.2 | 1.7 |
| pipecat | ar | 1.1 | 1.8 |
| livekit | en | 0.3 | 0.4 |
| livekit | ar | 0.3 | 0.4 |

## Harness overhead against the raw baseline (ms)

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| livekit | ar | +17.4 | +19.4 |
| livekit | en | +17.3 | +18.2 |
| pipecat | ar | +3.5 | +3.0 |
| pipecat | en | +3.7 | +17.4 |
