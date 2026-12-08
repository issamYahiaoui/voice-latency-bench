## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `40ab6fa`; Linux x86_64, 4 CPUs; 2026-12-08T08:01:48.986546+00:00.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.2 / 100.3 | 200.5 / 200.5 | 501.0 / 501.1 | 702.0 / 702.0 | 702.0 / 702.0 | 50.8 / 50.8 |
| raw | ar | 100.3 / 100.3 | 200.5 / 200.5 | 501.1 / 501.1 | 702.0 / 702.1 | 702.0 / 702.1 | 50.8 / 50.8 |
| pipecat | en | 100.6 / 100.6 | 201.0 / 201.0 | 502.1 / 502.2 | 703.7 / 704.6 | 703.9 / 704.8 | 51.9 / 52.0 |
| pipecat | ar | 100.6 / 100.6 | 201.0 / 201.1 | 502.1 / 502.2 | 703.7 / 704.2 | 703.9 / 704.4 | 51.9 / 52.0 |
| livekit | en | 100.4 / 100.4 | 200.8 / 200.9 | 503.3 / 503.6 | 716.4 / 717.0 | 716.7 / 717.3 | 64.5 / 64.8 |
| livekit | ar | 100.4 / 100.4 | 200.8 / 200.9 | 503.2 / 503.3 | 716.4 / 716.6 | 716.6 / 716.8 | 64.5 / 64.6 |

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
| livekit | ar | +14.6 | +14.8 |
| livekit | en | +14.7 | +15.2 |
| pipecat | ar | +1.8 | +2.3 |
| pipecat | en | +1.9 | +2.7 |
