# 2. A virtual clock for deterministic runs, a monotonic clock for measurement

Status: accepted

## Context

The spec requires that a run with fakes yields identical results twice. Real time never
repeats exactly, so a run on a real clock cannot meet that, however fixed the fake delays.

## Decision

Two clock adapters behind the `Clock` port (strategy pattern):

- `VirtualClock`: time advances only when a fake sleeps. Harness code costs zero virtual
  time, so results are bit-for-bit identical and every stage equals the configured delays.
  Used by `examples/fake.yaml` and the determinism test.
- `MonotonicClock`: real time. Used by `make bench` with fakes that have fixed, known delays,
  so anything above the delays is the harness's own overhead (STANDARDS 4.13).

Metadata that varies between machines is pinned under the virtual clock.

## Consequences

The virtual clock cannot measure overhead and is never used for the headline numbers. It
proves that measurement, aggregation and reporting are deterministic.
