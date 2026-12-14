## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `a2fa850`; Linux x86_64, 4 CPUs; 2026-12-14T08:12:28.903677+00:00.

Tables up to the concurrency sweep are at 1 concurrent session per harness.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.3 / 100.3 | 200.5 / 200.6 | 501.1 / 501.2 | 702.0 / 702.3 | 702.0 / 702.3 | 50.8 / 51.0 |
| raw | ar | 100.2 / 100.3 | 200.5 / 200.6 | 501.1 / 501.1 | 702.0 / 702.2 | 702.0 / 702.2 | 50.7 / 50.9 |
| pipecat | en | 100.6 / 100.7 | 201.1 / 201.2 | 502.3 / 502.4 | 704.8 / 705.7 | 705.0 / 705.9 | 52.5 / 53.0 |
| pipecat | ar | 100.6 / 100.7 | 201.1 / 201.2 | 502.3 / 502.4 | 705.1 / 705.6 | 705.3 / 705.8 | 52.7 / 52.9 |
| livekit | en | 100.5 / 100.5 | 200.9 / 201.0 | 503.6 / 504.6 | 717.6 / 718.8 | 717.9 / 719.1 | 65.6 / 66.7 |
| livekit | ar | 100.5 / 100.5 | 200.9 / 201.0 | 503.6 / 504.0 | 717.7 / 718.5 | 718.0 / 718.8 | 65.7 / 66.1 |

## Time to stop audio after a barge-in (ms)

The user talks over each reply 100 ms after its first audio; this is the time from then until the harness has stopped handing the reply's audio to its output.

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| raw | en | 0.1 | 0.1 |
| raw | ar | 0.1 | 0.1 |
| pipecat | en | 0.9 | 0.9 |
| pipecat | ar | 0.9 | 1.0 |
| livekit | en | 0.3 | 0.3 |
| livekit | ar | 0.3 | 0.3 |

## CPU and memory per turn

CPU is user plus system time of the whole process during each measured turn (`getrusage`), in ms. Peak RSS is the process memory high-water mark after the group, in MiB; harnesses share one process and run in order, so it never falls. Growth is how far the group's measured turns raised it.

| Harness | Lang | CPU p50 | CPU p95 | Peak RSS | Growth |
|---|---|---:|---:|---:|---:|
| raw | en | 1.7 | 2.2 | 118.9 | 0.0 |
| raw | ar | 1.6 | 2.0 | 118.9 | 0.0 |
| pipecat | en | 9.5 | 10.4 | 118.9 | 0.0 |
| pipecat | ar | 9.8 | 10.5 | 118.9 | 0.0 |
| livekit | en | 12.1 | 13.6 | 173.6 | 1.0 |
| livekit | ar | 12.6 | 13.0 | 175.0 | 1.1 |

## Harness overhead against the raw baseline (ms)

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| livekit | ar | +16.1 | +16.6 |
| livekit | en | +15.9 | +16.7 |
| pipecat | ar | +3.3 | +3.6 |
| pipecat | en | +2.9 | +3.6 |

## Concurrency sweep: time to first audio (ms)

Each level runs that many sessions of a harness at once, each with its own pipeline, for 30 measured turns each; p50 and p95 are over every session's turns. Overhead is against the raw baseline at the same level.

| Harness | Lang | Sessions | Turns | p50 | p95 | Overhead p50 | Overhead p95 |
|---|---|---:|---:|---:|---:|---:|---:|
| livekit | ar | 1 | 30 | 718.0 | 718.8 | +16.1 | +16.6 |
| livekit | ar | 4 | 120 | 724.5 | 726.2 | +22.1 | +23.4 |
| livekit | ar | 16 | 480 | 729.5 | 981.1 | +25.5 | +276.7 |
| livekit | en | 1 | 30 | 717.9 | 719.1 | +15.9 | +16.7 |
| livekit | en | 4 | 120 | 723.0 | 725.3 | +20.7 | +23.0 |
| livekit | en | 16 | 480 | 728.6 | 919.9 | +25.1 | +215.8 |
| pipecat | ar | 1 | 30 | 705.3 | 705.8 | +3.3 | +3.6 |
| pipecat | ar | 4 | 120 | 707.6 | 708.1 | +5.2 | +5.3 |
| pipecat | ar | 16 | 480 | 708.9 | 714.2 | +4.9 | +9.8 |
| pipecat | en | 1 | 30 | 705.0 | 705.9 | +2.9 | +3.6 |
| pipecat | en | 4 | 120 | 707.4 | 707.7 | +5.1 | +5.4 |
| pipecat | en | 16 | 480 | 711.0 | 719.1 | +7.5 | +15.0 |
| raw | ar | 1 | 30 | 702.0 | 702.2 |  |  |
| raw | ar | 4 | 120 | 702.4 | 702.7 |  |  |
| raw | ar | 16 | 480 | 703.9 | 704.3 |  |  |
| raw | en | 1 | 30 | 702.0 | 702.3 |  |  |
| raw | en | 4 | 120 | 702.2 | 702.4 |  |  |
| raw | en | 16 | 480 | 703.5 | 704.1 |  |  |
