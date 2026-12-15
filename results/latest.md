## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `53e3684`; Linux x86_64, 4 CPUs; 2026-12-15T08:42:04.263120+00:00.

Tables up to the concurrency sweep are at 1 concurrent session per harness.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.2 / 100.3 | 200.4 / 200.5 | 500.9 / 501.0 | 701.6 / 701.9 | 701.6 / 701.9 | 50.6 / 50.6 |
| raw | ar | 100.2 / 100.3 | 200.4 / 200.5 | 501.0 / 501.1 | 701.8 / 701.9 | 701.8 / 701.9 | 50.6 / 50.7 |
| raw | fr | 100.2 / 100.3 | 200.5 / 200.5 | 501.0 / 501.1 | 701.7 / 702.1 | 701.7 / 702.1 | 50.6 / 50.8 |
| raw | es | 100.2 / 100.3 | 200.5 / 200.6 | 501.0 / 501.2 | 701.8 / 702.2 | 701.8 / 702.2 | 50.6 / 50.8 |
| pipecat | en | 100.5 / 100.6 | 200.8 / 201.1 | 501.9 / 502.2 | 703.9 / 704.4 | 704.0 / 704.7 | 51.6 / 52.4 |
| pipecat | ar | 100.5 / 100.7 | 200.9 / 201.1 | 502.0 / 502.3 | 704.0 / 704.8 | 704.2 / 705.0 | 51.7 / 52.6 |
| pipecat | fr | 100.5 / 100.6 | 201.0 / 201.1 | 502.1 / 502.6 | 704.1 / 705.0 | 704.2 / 705.3 | 51.7 / 52.7 |
| pipecat | es | 100.5 / 100.6 | 201.0 / 201.0 | 502.1 / 502.2 | 704.2 / 704.6 | 704.4 / 704.8 | 51.8 / 52.2 |
| livekit | en | 100.4 / 100.5 | 200.9 / 201.1 | 503.5 / 505.5 | 717.5 / 719.3 | 717.8 / 719.5 | 65.5 / 67.2 |
| livekit | ar | 100.4 / 100.5 | 200.9 / 201.0 | 503.5 / 504.7 | 717.5 / 719.2 | 717.7 / 719.5 | 65.6 / 67.1 |
| livekit | fr | 100.5 / 100.5 | 200.9 / 200.9 | 503.5 / 504.5 | 717.6 / 718.8 | 717.9 / 719.1 | 65.7 / 66.7 |
| livekit | es | 100.4 / 100.5 | 200.9 / 201.0 | 503.3 / 505.0 | 717.4 / 718.5 | 717.6 / 718.7 | 65.5 / 66.3 |

## Time to stop audio after a barge-in (ms)

The user talks over each reply 100 ms after its first audio; this is the time from then until the harness has stopped handing the reply's audio to its output.

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| raw | en | 0.0 | 0.1 |
| raw | ar | 0.0 | 0.1 |
| raw | fr | 0.0 | 0.1 |
| raw | es | 0.0 | 0.1 |
| pipecat | en | 0.6 | 0.8 |
| pipecat | ar | 0.6 | 0.8 |
| pipecat | fr | 0.7 | 0.8 |
| pipecat | es | 0.7 | 0.8 |
| livekit | en | 0.2 | 0.3 |
| livekit | ar | 0.2 | 0.3 |
| livekit | fr | 0.2 | 0.3 |
| livekit | es | 0.2 | 0.3 |

## CPU and memory per turn

CPU is user plus system time of the whole process during each measured turn (`getrusage`), in ms. Peak RSS is the process memory high-water mark after the group, in MiB; harnesses share one process and run in order, so it never falls. Growth is how far the group's measured turns raised it.

| Harness | Lang | CPU p50 | CPU p95 | Peak RSS | Growth |
|---|---|---:|---:|---:|---:|
| raw | en | 1.0 | 1.2 | 116.2 | 0.0 |
| raw | ar | 1.2 | 1.4 | 116.2 | 0.0 |
| raw | fr | 1.2 | 1.7 | 116.2 | 0.0 |
| raw | es | 1.2 | 1.6 | 116.2 | 0.0 |
| pipecat | en | 6.2 | 8.3 | 120.9 | 0.0 |
| pipecat | ar | 6.2 | 8.9 | 120.9 | 0.0 |
| pipecat | fr | 6.8 | 8.6 | 120.9 | 0.0 |
| pipecat | es | 7.0 | 8.4 | 121.0 | 0.0 |
| livekit | en | 12.0 | 14.3 | 178.3 | 1.1 |
| livekit | ar | 12.2 | 13.9 | 179.5 | 1.1 |
| livekit | fr | 12.5 | 13.6 | 180.8 | 1.1 |
| livekit | es | 11.9 | 13.2 | 182.0 | 1.1 |

## Harness overhead against the raw baseline (ms)

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| livekit | ar | +15.9 | +17.5 |
| livekit | en | +16.2 | +17.6 |
| livekit | es | +15.9 | +16.6 |
| livekit | fr | +16.1 | +17.0 |
| pipecat | ar | +2.4 | +3.0 |
| pipecat | en | +2.4 | +2.7 |
| pipecat | es | +2.6 | +2.7 |
| pipecat | fr | +2.5 | +3.2 |

## Concurrency sweep: time to first audio (ms)

Each level runs that many sessions of a harness at once, each with its own pipeline, for 30 measured turns each; p50 and p95 are over every session's turns. Overhead is against the raw baseline at the same level.

| Harness | Lang | Sessions | Turns | p50 | p95 | Overhead p50 | Overhead p95 |
|---|---|---:|---:|---:|---:|---:|---:|
| livekit | ar | 1 | 30 | 717.7 | 719.5 | +15.9 | +17.5 |
| livekit | ar | 4 | 120 | 723.1 | 725.0 | +20.9 | +22.5 |
| livekit | ar | 16 | 480 | 725.4 | 996.0 | +22.1 | +292.1 |
| livekit | en | 1 | 30 | 717.8 | 719.5 | +16.2 | +17.6 |
| livekit | en | 4 | 120 | 723.2 | 724.1 | +20.9 | +21.5 |
| livekit | en | 16 | 480 | 726.8 | 906.1 | +23.2 | +201.9 |
| livekit | es | 1 | 30 | 717.6 | 718.7 | +15.9 | +16.6 |
| livekit | es | 4 | 120 | 722.3 | 723.5 | +19.7 | +20.6 |
| livekit | es | 16 | 480 | 726.8 | 1060.6 | +23.7 | +357.1 |
| livekit | fr | 1 | 30 | 717.9 | 719.1 | +16.1 | +17.0 |
| livekit | fr | 4 | 120 | 723.0 | 724.5 | +20.4 | +21.4 |
| livekit | fr | 16 | 480 | 729.5 | 1017.0 | +26.4 | +313.5 |
| pipecat | ar | 1 | 30 | 704.2 | 705.0 | +2.4 | +3.0 |
| pipecat | ar | 4 | 120 | 706.3 | 707.4 | +4.1 | +4.9 |
| pipecat | ar | 16 | 480 | 709.7 | 716.0 | +6.4 | +12.1 |
| pipecat | en | 1 | 30 | 704.0 | 704.7 | +2.4 | +2.7 |
| pipecat | en | 4 | 120 | 706.2 | 707.2 | +4.0 | +4.5 |
| pipecat | en | 16 | 480 | 708.3 | 714.2 | +4.8 | +10.0 |
| pipecat | es | 1 | 30 | 704.4 | 704.8 | +2.6 | +2.7 |
| pipecat | es | 4 | 120 | 706.2 | 707.2 | +3.7 | +4.3 |
| pipecat | es | 16 | 480 | 709.4 | 712.0 | +6.2 | +8.5 |
| pipecat | fr | 1 | 30 | 704.2 | 705.3 | +2.5 | +3.2 |
| pipecat | fr | 4 | 120 | 705.8 | 706.9 | +3.3 | +3.8 |
| pipecat | fr | 16 | 480 | 710.2 | 712.7 | +7.1 | +9.1 |
| raw | ar | 1 | 30 | 701.8 | 701.9 |  |  |
| raw | ar | 4 | 120 | 702.2 | 702.5 |  |  |
| raw | ar | 16 | 480 | 703.3 | 703.9 |  |  |
| raw | en | 1 | 30 | 701.6 | 701.9 |  |  |
| raw | en | 4 | 120 | 702.3 | 702.7 |  |  |
| raw | en | 16 | 480 | 703.6 | 704.2 |  |  |
| raw | es | 1 | 30 | 701.8 | 702.2 |  |  |
| raw | es | 4 | 120 | 702.6 | 702.9 |  |  |
| raw | es | 16 | 480 | 703.1 | 703.5 |  |  |
| raw | fr | 1 | 30 | 701.7 | 702.1 |  |  |
| raw | fr | 4 | 120 | 702.6 | 703.1 |  |  |
| raw | fr | 16 | 480 | 703.1 | 703.6 |  |  |
