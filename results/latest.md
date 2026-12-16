## Time to first audio (ms, p50 / p95)

30 measured turns per row after 5 warm-up turns; clock `monotonic`; commit `5391042`; Linux x86_64, 4 CPUs; 2026-12-16T08:25:35.128937+00:00.

Tables up to the concurrency sweep are at 1 concurrent session per harness.

| Harness | Lang | STT partial | STT final | LLM 1st token | TTS 1st byte | First audio | Glue |
|---|---|---:|---:|---:|---:|---:|---:|
| raw | en | 100.3 / 100.3 | 200.6 / 200.6 | 501.1 / 501.2 | 702.3 / 702.5 | 702.3 / 702.5 | 50.9 / 51.1 |
| raw | ar | 100.3 / 100.3 | 200.5 / 200.7 | 501.1 / 501.3 | 702.3 / 702.4 | 702.3 / 702.4 | 50.9 / 51.0 |
| raw | fr | 100.3 / 100.3 | 200.6 / 200.7 | 501.2 / 501.3 | 702.3 / 702.4 | 702.3 / 702.4 | 50.9 / 51.0 |
| raw | es | 100.3 / 100.3 | 200.6 / 200.7 | 501.1 / 501.3 | 702.3 / 702.4 | 702.3 / 702.4 | 50.9 / 51.1 |
| pipecat | en | 100.6 / 100.7 | 201.1 / 201.2 | 502.3 / 502.4 | 704.3 / 704.6 | 704.5 / 704.8 | 52.3 / 52.4 |
| pipecat | ar | 100.6 / 100.7 | 201.1 / 201.2 | 502.2 / 502.4 | 704.2 / 704.6 | 704.4 / 704.8 | 52.2 / 52.3 |
| pipecat | fr | 100.6 / 100.7 | 201.0 / 201.2 | 502.2 / 502.3 | 704.0 / 704.3 | 704.2 / 704.6 | 52.1 / 52.3 |
| pipecat | es | 100.6 / 100.7 | 201.0 / 201.1 | 502.1 / 502.2 | 703.9 / 704.4 | 704.1 / 704.5 | 52.1 / 52.3 |
| livekit | en | 100.4 / 100.4 | 200.7 / 200.8 | 502.7 / 503.8 | 715.7 / 717.0 | 715.9 / 717.2 | 64.0 / 64.4 |
| livekit | ar | 100.4 / 100.4 | 200.7 / 200.7 | 502.6 / 502.9 | 715.4 / 716.1 | 715.6 / 716.3 | 63.8 / 64.2 |
| livekit | fr | 100.4 / 100.4 | 200.7 / 200.9 | 502.9 / 504.2 | 716.1 / 717.1 | 716.3 / 717.3 | 64.3 / 65.4 |
| livekit | es | 100.4 / 100.4 | 200.7 / 200.8 | 502.7 / 503.0 | 715.5 / 716.8 | 715.7 / 717.0 | 63.9 / 64.5 |

## Time to stop audio after a barge-in (ms)

The user talks over each reply 100 ms after its first audio; this is the time from then until the harness has stopped handing the reply's audio to its output.

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| raw | en | 0.1 | 0.1 |
| raw | ar | 0.1 | 0.1 |
| raw | fr | 0.1 | 0.1 |
| raw | es | 0.1 | 0.1 |
| pipecat | en | 0.8 | 0.9 |
| pipecat | ar | 0.8 | 0.8 |
| pipecat | fr | 0.8 | 0.8 |
| pipecat | es | 0.8 | 0.8 |
| livekit | en | 0.1 | 0.2 |
| livekit | ar | 0.1 | 0.2 |
| livekit | fr | 0.2 | 0.2 |
| livekit | es | 0.1 | 0.2 |

## CPU and memory per turn

CPU is user plus system time of the whole process during each measured turn (`getrusage`), in ms. Peak RSS is the process memory high-water mark after the group, in MiB; harnesses share one process and run in order, so it never falls. Growth is how far the group's measured turns raised it.

| Harness | Lang | CPU p50 | CPU p95 | Peak RSS | Growth |
|---|---|---:|---:|---:|---:|
| raw | en | 2.0 | 2.2 | 123.7 | 0.0 |
| raw | ar | 2.0 | 2.1 | 123.7 | 0.0 |
| raw | fr | 2.0 | 2.2 | 123.7 | 0.0 |
| raw | es | 1.9 | 2.0 | 123.7 | 0.0 |
| pipecat | en | 8.6 | 9.2 | 123.7 | 0.0 |
| pipecat | ar | 8.3 | 8.9 | 123.7 | 0.0 |
| pipecat | fr | 8.1 | 8.5 | 123.7 | 0.0 |
| pipecat | es | 8.0 | 8.5 | 123.7 | 0.0 |
| livekit | en | 8.3 | 9.6 | 176.0 | 0.9 |
| livekit | ar | 8.0 | 8.9 | 177.5 | 1.2 |
| livekit | fr | 8.8 | 9.9 | 178.7 | 1.1 |
| livekit | es | 8.2 | 9.7 | 179.8 | 0.9 |

## Harness overhead against the raw baseline (ms)

| Harness | Lang | p50 | p95 |
|---|---|---:|---:|
| livekit | ar | +13.4 | +13.9 |
| livekit | en | +13.7 | +14.7 |
| livekit | es | +13.4 | +14.6 |
| livekit | fr | +14.0 | +14.9 |
| pipecat | ar | +2.1 | +2.4 |
| pipecat | en | +2.3 | +2.3 |
| pipecat | es | +1.8 | +2.1 |
| pipecat | fr | +1.9 | +2.1 |

## Concurrency sweep: time to first audio (ms)

Each level runs that many sessions of a harness at once, each with its own pipeline, for 30 measured turns each; p50 and p95 are over every session's turns. Overhead is against the raw baseline at the same level.

| Harness | Lang | Sessions | Turns | p50 | p95 | Overhead p50 | Overhead p95 |
|---|---|---:|---:|---:|---:|---:|---:|
| livekit | ar | 1 | 30 | 715.6 | 716.3 | +13.4 | +13.9 |
| livekit | ar | 4 | 120 | 722.2 | 723.7 | +19.6 | +21.0 |
| livekit | ar | 16 | 480 | 724.0 | 834.3 | +20.7 | +130.5 |
| livekit | en | 1 | 30 | 715.9 | 717.2 | +13.7 | +14.7 |
| livekit | en | 4 | 120 | 721.1 | 723.6 | +18.4 | +20.7 |
| livekit | en | 16 | 480 | 725.4 | 820.6 | +21.8 | +116.7 |
| livekit | es | 1 | 30 | 715.7 | 717.0 | +13.4 | +14.6 |
| livekit | es | 4 | 120 | 720.8 | 722.8 | +18.3 | +20.1 |
| livekit | es | 16 | 480 | 729.8 | 775.4 | +26.1 | +71.5 |
| livekit | fr | 1 | 30 | 716.3 | 717.3 | +14.0 | +14.9 |
| livekit | fr | 4 | 120 | 721.9 | 723.3 | +19.4 | +20.5 |
| livekit | fr | 16 | 480 | 727.4 | 854.6 | +23.9 | +150.7 |
| pipecat | ar | 1 | 30 | 704.4 | 704.8 | +2.1 | +2.4 |
| pipecat | ar | 4 | 120 | 706.9 | 707.4 | +4.3 | +4.6 |
| pipecat | ar | 16 | 480 | 708.8 | 717.1 | +5.5 | +13.3 |
| pipecat | en | 1 | 30 | 704.5 | 704.8 | +2.3 | +2.3 |
| pipecat | en | 4 | 120 | 707.5 | 708.0 | +4.8 | +5.1 |
| pipecat | en | 16 | 480 | 710.8 | 716.2 | +7.2 | +12.2 |
| pipecat | es | 1 | 30 | 704.1 | 704.5 | +1.8 | +2.1 |
| pipecat | es | 4 | 120 | 707.1 | 707.6 | +4.5 | +4.9 |
| pipecat | es | 16 | 480 | 708.8 | 715.4 | +5.1 | +11.4 |
| pipecat | fr | 1 | 30 | 704.2 | 704.6 | +1.9 | +2.1 |
| pipecat | fr | 4 | 120 | 706.8 | 707.5 | +4.3 | +4.7 |
| pipecat | fr | 16 | 480 | 710.4 | 715.5 | +6.9 | +11.7 |
| raw | ar | 1 | 30 | 702.3 | 702.4 |  |  |
| raw | ar | 4 | 120 | 702.6 | 702.7 |  |  |
| raw | ar | 16 | 480 | 703.4 | 703.8 |  |  |
| raw | en | 1 | 30 | 702.3 | 702.5 |  |  |
| raw | en | 4 | 120 | 702.6 | 702.9 |  |  |
| raw | en | 16 | 480 | 703.6 | 704.0 |  |  |
| raw | es | 1 | 30 | 702.3 | 702.4 |  |  |
| raw | es | 4 | 120 | 702.5 | 702.7 |  |  |
| raw | es | 16 | 480 | 703.7 | 704.0 |  |  |
| raw | fr | 1 | 30 | 702.3 | 702.4 |  |  |
| raw | fr | 4 | 120 | 702.6 | 702.8 |  |  |
| raw | fr | 16 | 480 | 703.5 | 703.9 |  |  |
