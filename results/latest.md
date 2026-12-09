## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `f7ceec5`; Linux x86_64, 4 CPUs; 2026-12-09T08:02:16.527643+00:00.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.2 / 100.2 | 200.3 / 200.4 | 500.8 / 500.9 | 701.5 / 701.7 | 701.5 / 701.7 | 50.6 / 50.6 |
| raw | ar | 100.2 / 100.2 | 200.3 / 200.4 | 500.8 / 500.9 | 701.5 / 701.7 | 701.5 / 701.7 | 50.6 / 50.6 |
| pipecat | en | 100.5 / 100.5 | 200.7 / 200.9 | 501.5 / 502.0 | 703.4 / 704.0 | 703.6 / 704.1 | 51.4 / 51.6 |
| pipecat | ar | 100.5 / 100.5 | 200.8 / 201.0 | 501.8 / 502.0 | 703.7 / 704.1 | 703.8 / 704.3 | 51.5 / 51.9 |
| livekit | en | 100.3 / 100.4 | 200.6 / 200.7 | 502.5 / 503.1 | 714.9 / 716.0 | 715.1 / 716.2 | 63.4 / 63.8 |
| livekit | ar | 100.3 / 100.4 | 200.6 / 200.8 | 502.7 / 503.9 | 715.1 / 716.7 | 715.3 / 716.9 | 63.6 / 65.1 |

## Time to stop audio after a barge-in (ms)

The user talks over each reply 100 ms after its first audio; this is the time from then until the harness has stopped handing the reply's audio to its output.

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| raw | en | 0.0 | 0.1 |
| raw | ar | 0.0 | 0.1 |
| pipecat | en | 0.6 | 0.7 |
| pipecat | ar | 0.6 | 0.8 |
| livekit | en | 0.1 | 0.1 |
| livekit | ar | 0.1 | 0.2 |

## CPU and memory per turn

CPU is user plus system time of the whole process during each measured turn (`getrusage`), in ms. Peak RSS is the process memory high-water mark after the group, in MiB; harnesses share one process and run in order, so it never falls. Growth is how far the group's measured turns raised it.

| Harness | Lang | CPU p50 | CPU p95 | Peak RSS | Growth |
|---|---|---:|---:|---:|---:|
| raw | en | 0.9 | 1.0 | 124.7 | 0.0 |
| raw | ar | 0.9 | 1.1 | 124.7 | 0.0 |
| pipecat | en | 5.5 | 6.3 | 124.7 | 0.0 |
| pipecat | ar | 5.9 | 7.0 | 124.7 | 0.0 |
| livekit | en | 6.8 | 7.8 | 172.8 | 1.2 |
| livekit | ar | 7.2 | 9.2 | 174.1 | 1.1 |

## Harness overhead against the raw baseline (ms)

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| livekit | ar | +13.8 | +15.2 |
| livekit | en | +13.6 | +14.5 |
| pipecat | ar | +2.3 | +2.6 |
| pipecat | en | +2.1 | +2.4 |
