# 11. CPU and memory per turn from `getrusage`, in one process

Status: accepted

## Context

Harness overhead in milliseconds says how much later the first audio comes. It does not say
how much CPU a harness burns per turn, and on a server that, not latency, decides how many
calls fit on one machine. Memory matters the same way.

## Decision

- A `ResourceMeter` port with one reading, `sample() -> ResourceUsage`: the process's CPU
  time (user plus system, every thread) and its peak resident set size. The adapter is
  `RusageMeter`, on `resource.getrusage(RUSAGE_SELF)`. `ru_maxrss` is in KiB on Linux and in
  bytes on macOS; the adapter converts both to bytes.
- `run_bench` reads the meter right before and right after each measured turn, never during
  warm-up. Readings are taken outside `pipeline.run`, so they do not move any timing.
- Each sample carries `cpu_ms` and `peak_rss_mb`. Each group carries `resources`: CPU p50,
  p95 and mean per turn, the peak RSS after the group, and `peak_rss_growth_mb`, how far the
  group's measured turns raised it. The run's meta says `resources: getrusage` or `off`.
- The fields are optional, so documents written before them still load (schema version 2).
- Virtual-clock runs use no meter: CPU time differs on every run, and those runs exist to be
  byte-identical.

## Consequences

- Harnesses run one after another in one process, so peak RSS is a high-water mark: a
  harness that runs after a heavier one shows the heavier one's peak. Running each harness in
  its own process would isolate it, at the cost of a second process model in the bench.
- Harness modules are imported when the harness is built, before its turns, so import memory
  shows in peak RSS and not in growth. Growth is what the turns themselves add.
- CPU per turn includes the fake providers' own work, which is identical for every harness,
  so differences between harnesses are the harness's.
- Windows and WebAssembly builds of Python have no `resource` module; there the run records
  `resources: off`.
