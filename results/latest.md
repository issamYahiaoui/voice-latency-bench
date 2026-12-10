## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `f8f72f1`; Linux x86_64, 4 CPUs; 2026-12-10T08:20:22.657109+00:00.

Tables up to the concurrency sweep are at 1 concurrent session per harness.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.2 / 100.3 | 200.5 / 200.6 | 501.1 / 501.2 | 702.2 / 702.4 | 702.2 / 702.4 | 50.9 / 51.1 |
| raw | ar | 100.3 / 100.3 | 200.5 / 200.6 | 501.1 / 501.2 | 702.1 / 702.4 | 702.1 / 702.4 | 50.9 / 51.1 |
| pipecat | en | 100.6 / 100.7 | 201.1 / 201.2 | 502.4 / 502.4 | 704.6 / 704.7 | 704.8 / 704.9 | 52.4 / 52.5 |
| pipecat | ar | 100.6 / 100.7 | 201.1 / 201.2 | 502.4 / 502.4 | 704.6 / 704.9 | 704.8 / 705.2 | 52.4 / 52.5 |
| livekit | en | 100.5 / 100.5 | 201.0 / 201.1 | 503.7 / 503.9 | 717.8 / 718.4 | 718.1 / 718.7 | 65.5 / 65.8 |
| livekit | ar | 100.5 / 100.5 | 201.0 / 201.0 | 503.6 / 503.8 | 717.5 / 717.8 | 717.8 / 718.1 | 65.2 / 65.4 |

## Time to stop audio after a barge-in (ms)

The user talks over each reply 100 ms after its first audio; this is the time from then until the harness has stopped handing the reply's audio to its output.

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| raw | en | 0.1 | 0.1 |
| raw | ar | 0.1 | 0.1 |
| pipecat | en | 0.9 | 0.9 |
| pipecat | ar | 0.9 | 1.0 |
| livekit | en | 0.2 | 0.3 |
| livekit | ar | 0.2 | 0.2 |

## CPU and memory per turn

CPU is user plus system time of the whole process during each measured turn (`getrusage`), in ms. Peak RSS is the process memory high-water mark after the group, in MiB; harnesses share one process and run in order, so it never falls. Growth is how far the group's measured turns raised it.

| Harness | Lang | CPU p50 | CPU p95 | Peak RSS | Growth |
|---|---|---:|---:|---:|---:|
| raw | en | 1.8 | 2.1 | 127.2 | 0.0 |
| raw | ar | 1.7 | 1.9 | 127.2 | 0.0 |
| pipecat | en | 9.2 | 9.6 | 127.2 | 0.0 |
| pipecat | ar | 9.3 | 10.1 | 127.2 | 0.0 |
| livekit | en | 12.2 | 12.9 | 176.8 | 1.1 |
| livekit | ar | 11.0 | 12.3 | 178.0 | 1.1 |

## Harness overhead against the raw baseline (ms)

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| livekit | ar | +15.7 | +15.7 |
| livekit | en | +15.9 | +16.3 |
| pipecat | ar | +2.7 | +2.8 |
| pipecat | en | +2.6 | +2.5 |

## Concurrency sweep: time to first audio (ms)

Each level runs that many sessions of a harness at once, each with its own pipeline, for 30 measured turns each; p50 and p95 are over every session's turns. Overhead is against the raw baseline at the same level.

| Harness | Lang | Sessions | Turns | p50 | p95 | Overhead p50 | Overhead p95 |
|---|---|---:|---:|---:|---:|---:|---:|
| livekit | ar | 1 | 30 | 717.8 | 718.1 | +15.7 | +15.7 |
| livekit | ar | 4 | 120 | 722.4 | 724.1 | +19.8 | +21.2 |
| livekit | ar | 16 | 480 | 728.5 | 851.0 | +24.7 | +146.9 |
| livekit | en | 1 | 30 | 718.1 | 718.7 | +15.9 | +16.3 |
| livekit | en | 4 | 120 | 723.9 | 725.7 | +21.3 | +22.9 |
| livekit | en | 16 | 480 | 727.4 | 831.3 | +23.6 | +127.2 |
| pipecat | ar | 1 | 30 | 704.8 | 705.2 | +2.7 | +2.8 |
| pipecat | ar | 4 | 120 | 707.4 | 708.0 | +4.8 | +5.1 |
| pipecat | ar | 16 | 480 | 711.6 | 723.2 | +7.8 | +19.1 |
| pipecat | en | 1 | 30 | 704.8 | 704.9 | +2.6 | +2.5 |
| pipecat | en | 4 | 120 | 707.6 | 708.1 | +5.0 | +5.2 |
| pipecat | en | 16 | 480 | 709.5 | 714.4 | +5.7 | +10.3 |
| raw | ar | 1 | 30 | 702.1 | 702.4 |  |  |
| raw | ar | 4 | 120 | 702.6 | 702.9 |  |  |
| raw | ar | 16 | 480 | 703.8 | 704.1 |  |  |
| raw | en | 1 | 30 | 702.2 | 702.4 |  |  |
| raw | en | 4 | 120 | 702.6 | 702.8 |  |  |
| raw | en | 16 | 480 | 703.8 | 704.1 |  |  |
