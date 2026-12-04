## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `8cd9a19`; Linux x86_64, 4 CPUs; 2026-12-04T08:09:40.927341+00:00.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.2 / 100.3 | 200.5 / 200.5 | 501.0 / 501.1 | 701.9 / 702.1 | 701.9 / 702.1 | 50.7 / 50.9 |
| raw | ar | 100.2 / 100.3 | 200.5 / 200.6 | 501.0 / 501.2 | 701.8 / 702.0 | 701.8 / 702.0 | 50.6 / 50.8 |
| pipecat | en | 100.5 / 100.6 | 200.9 / 201.0 | 502.0 / 502.1 | 704.1 / 704.7 | 704.3 / 704.9 | 51.7 / 52.0 |
| pipecat | ar | 100.5 / 100.6 | 200.9 / 201.0 | 502.0 / 502.1 | 704.2 / 704.6 | 704.3 / 704.9 | 51.8 / 52.2 |
| livekit | en | 100.4 / 100.4 | 200.8 / 200.9 | 503.2 / 504.5 | 716.6 / 717.9 | 716.9 / 718.2 | 64.6 / 65.8 |
| livekit | ar | 100.4 / 100.4 | 200.8 / 200.9 | 503.1 / 503.3 | 716.2 / 716.9 | 716.5 / 717.1 | 64.4 / 65.0 |

## Time to stop audio after a barge-in (ms)

The user talks over each reply 100 ms after its first audio; this is the time from then until the harness has stopped handing the reply's audio to its output.

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| raw | en | 0.1 | 0.1 |
| raw | ar | 0.1 | 0.1 |
| pipecat | en | 0.7 | 0.8 |
| pipecat | ar | 0.7 | 0.8 |
| livekit | en | 0.2 | 0.2 |
| livekit | ar | 0.2 | 0.2 |

## Harness overhead against the raw baseline (ms)

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| livekit | ar | +14.7 | +15.1 |
| livekit | en | +15.0 | +16.1 |
| pipecat | ar | +2.5 | +2.8 |
| pipecat | en | +2.4 | +2.8 |
