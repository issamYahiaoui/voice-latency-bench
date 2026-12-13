## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `8aa4e01`; Linux x86_64, 4 CPUs; 2026-12-13T13:42:19.675180+00:00.

Tables up to the concurrency sweep are at 1 concurrent session per harness.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.3 / 100.4 | 200.5 / 200.6 | 501.1 / 501.3 | 702.2 / 702.4 | 702.2 / 702.4 | 50.9 / 51.0 |
| raw | ar | 100.3 / 100.3 | 200.5 / 200.6 | 501.1 / 501.2 | 702.3 / 702.5 | 702.3 / 702.5 | 50.9 / 51.1 |
| pipecat | en | 100.7 / 100.7 | 201.1 / 201.2 | 502.3 / 502.4 | 704.3 / 704.8 | 704.6 / 705.0 | 52.3 / 52.4 |
| pipecat | ar | 100.6 / 100.7 | 201.2 / 201.2 | 502.4 / 502.5 | 704.4 / 704.8 | 704.6 / 705.0 | 52.3 / 52.5 |
| livekit | en | 100.4 / 100.5 | 200.9 / 201.0 | 503.5 / 504.3 | 717.2 / 718.3 | 717.5 / 718.5 | 65.0 / 66.1 |
| livekit | ar | 100.4 / 100.5 | 200.9 / 201.0 | 503.4 / 504.0 | 717.2 / 717.8 | 717.5 / 718.0 | 65.1 / 65.6 |

## Time to stop audio after a barge-in (ms)

The user talks over each reply 100 ms after its first audio; this is the time from then until the harness has stopped handing the reply's audio to its output.

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| raw | en | 0.1 | 0.1 |
| raw | ar | 0.1 | 0.1 |
| pipecat | en | 0.8 | 0.9 |
| pipecat | ar | 0.8 | 0.9 |
| livekit | en | 0.2 | 0.2 |
| livekit | ar | 0.2 | 0.2 |

## CPU and memory per turn

CPU is user plus system time of the whole process during each measured turn (`getrusage`), in ms. Peak RSS is the process memory high-water mark after the group, in MiB; harnesses share one process and run in order, so it never falls. Growth is how far the group's measured turns raised it.

| Harness | Lang | CPU p50 | CPU p95 | Peak RSS | Growth |
|---|---|---:|---:|---:|---:|
| raw | en | 1.9 | 2.2 | 124.5 | 0.0 |
| raw | ar | 2.0 | 2.4 | 124.5 | 0.0 |
| pipecat | en | 8.7 | 9.4 | 124.5 | 0.0 |
| pipecat | ar | 8.8 | 9.7 | 124.5 | 0.0 |
| livekit | en | 10.5 | 11.7 | 173.2 | 1.0 |
| livekit | ar | 10.6 | 11.2 | 174.4 | 1.1 |

## Harness overhead against the raw baseline (ms)

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| livekit | ar | +15.2 | +15.6 |
| livekit | en | +15.3 | +16.2 |
| pipecat | ar | +2.3 | +2.6 |
| pipecat | en | +2.4 | +2.6 |

## Concurrency sweep: time to first audio (ms)

Each level runs that many sessions of a harness at once, each with its own pipeline, for 30 measured turns each; p50 and p95 are over every session's turns. Overhead is against the raw baseline at the same level.

| Harness | Lang | Sessions | Turns | p50 | p95 | Overhead p50 | Overhead p95 |
|---|---|---:|---:|---:|---:|---:|---:|
| livekit | ar | 1 | 30 | 717.5 | 718.0 | +15.2 | +15.6 |
| livekit | ar | 4 | 120 | 724.6 | 725.8 | +21.8 | +22.8 |
| livekit | ar | 16 | 480 | 728.4 | 882.5 | +24.8 | +178.5 |
| livekit | en | 1 | 30 | 717.5 | 718.5 | +15.3 | +16.2 |
| livekit | en | 4 | 120 | 721.1 | 723.0 | +18.5 | +20.0 |
| livekit | en | 16 | 480 | 727.5 | 829.9 | +23.9 | +126.0 |
| pipecat | ar | 1 | 30 | 704.6 | 705.0 | +2.3 | +2.6 |
| pipecat | ar | 4 | 120 | 707.2 | 708.0 | +4.4 | +5.0 |
| pipecat | ar | 16 | 480 | 708.3 | 713.9 | +4.8 | +10.0 |
| pipecat | en | 1 | 30 | 704.6 | 705.0 | +2.4 | +2.6 |
| pipecat | en | 4 | 120 | 707.4 | 708.2 | +4.8 | +5.3 |
| pipecat | en | 16 | 480 | 709.7 | 714.7 | +6.1 | +10.7 |
| raw | ar | 1 | 30 | 702.3 | 702.5 |  |  |
| raw | ar | 4 | 120 | 702.8 | 703.0 |  |  |
| raw | ar | 16 | 480 | 703.6 | 704.0 |  |  |
| raw | en | 1 | 30 | 702.2 | 702.4 |  |  |
| raw | en | 4 | 120 | 702.6 | 702.9 |  |  |
| raw | en | 16 | 480 | 703.6 | 704.0 |  |  |
