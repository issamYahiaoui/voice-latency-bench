## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `82ba733`; Linux x86_64, 4 CPUs; 2026-12-07T07:58:13.713834+00:00.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.3 / 100.3 | 200.5 / 200.6 | 501.1 / 501.4 | 702.3 / 703.1 | 702.3 / 703.1 | 51.0 / 51.3 |
| raw | ar | 100.3 / 100.3 | 200.5 / 200.6 | 501.1 / 501.2 | 702.3 / 702.7 | 702.3 / 702.8 | 51.0 / 51.2 |
| pipecat | en | 100.6 / 100.9 | 201.0 / 201.3 | 502.1 / 502.6 | 704.5 / 705.1 | 704.7 / 705.3 | 52.3 / 52.6 |
| pipecat | ar | 100.6 / 101.2 | 201.0 / 201.7 | 502.1 / 503.0 | 704.5 / 705.3 | 704.7 / 705.8 | 52.2 / 52.7 |
| livekit | en | 100.4 / 100.8 | 200.8 / 201.3 | 503.2 / 504.0 | 716.7 / 719.2 | 717.0 / 719.4 | 64.8 / 66.1 |
| livekit | ar | 100.4 / 100.6 | 200.8 / 201.0 | 503.3 / 506.5 | 717.7 / 721.4 | 717.9 / 721.6 | 65.4 / 69.1 |

## Time to stop audio after a barge-in (ms)

The user talks over each reply 100 ms after its first audio; this is the time from then until the harness has stopped handing the reply's audio to its output.

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| raw | en | 0.1 | 0.1 |
| raw | ar | 0.1 | 0.1 |
| pipecat | en | 0.8 | 0.9 |
| pipecat | ar | 0.8 | 1.1 |
| livekit | en | 0.2 | 0.2 |
| livekit | ar | 0.2 | 0.3 |

## Harness overhead against the raw baseline (ms)

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| livekit | ar | +15.6 | +18.8 |
| livekit | en | +14.7 | +16.2 |
| pipecat | ar | +2.4 | +3.0 |
| pipecat | en | +2.4 | +2.2 |
