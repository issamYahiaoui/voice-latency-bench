## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `8c10273`; Linux x86_64, 4 CPUs; 2026-12-09T07:45:21.424639+00:00.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.4 / 100.5 | 200.7 / 201.0 | 501.5 / 501.8 | 703.1 / 703.6 | 703.1 / 703.6 | 51.4 / 51.7 |
| raw | ar | 100.4 / 101.1 | 200.8 / 202.2 | 501.5 / 503.0 | 703.4 / 704.8 | 703.4 / 704.8 | 51.4 / 52.0 |
| pipecat | en | 101.0 / 101.3 | 201.7 / 202.1 | 503.3 / 503.9 | 706.7 / 709.0 | 707.0 / 709.3 | 53.5 / 55.3 |
| pipecat | ar | 101.0 / 101.3 | 201.7 / 202.1 | 503.4 / 503.9 | 706.8 / 709.9 | 707.1 / 710.1 | 53.5 / 54.3 |
| livekit | en | 100.6 / 100.9 | 201.3 / 201.5 | 504.6 / 506.2 | 720.0 / 722.6 | 720.6 / 723.1 | 67.5 / 70.0 |
| livekit | ar | 100.6 / 100.9 | 201.3 / 201.6 | 504.7 / 506.8 | 720.1 / 723.0 | 720.6 / 723.4 | 67.5 / 70.1 |

## Time to stop audio after a barge-in (ms)

The user talks over each reply 100 ms after its first audio; this is the time from then until the harness has stopped handing the reply's audio to its output.

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| raw | en | 0.1 | 0.2 |
| raw | ar | 0.1 | 0.1 |
| pipecat | en | 1.2 | 1.5 |
| pipecat | ar | 1.1 | 1.4 |
| livekit | en | 0.3 | 0.4 |
| livekit | ar | 0.3 | 0.4 |

## CPU and memory per turn

CPU is user plus system time of the whole process during each measured turn (`getrusage`), in ms. Peak RSS is the process memory high-water mark after the group, in MiB; harnesses share one process and run in order, so it never falls. Growth is how far the group's measured turns raised it.

| Harness | Lang | CPU p50 | CPU p95 | Peak RSS | Growth |
|---|---|---:|---:|---:|---:|
| raw | en | 2.9 | 3.3 | 46.0 | 0.0 |
| raw | ar | 2.8 | 3.2 | 46.0 | 0.0 |
| pipecat | en | 13.2 | 15.1 | 104.5 | 0.0 |
| pipecat | ar | 12.9 | 15.2 | 104.5 | 0.0 |
| livekit | en | 15.8 | 17.6 | 154.1 | 1.9 |
| livekit | ar | 15.8 | 17.9 | 155.5 | 1.2 |

## Harness overhead against the raw baseline (ms)

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| livekit | ar | +17.3 | +18.6 |
| livekit | en | +17.4 | +19.5 |
| pipecat | ar | +3.8 | +5.3 |
| pipecat | en | +3.9 | +5.7 |
