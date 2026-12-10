# 12. Concurrency sweep in one event loop

Status: accepted

## Context

A harness that adds 2 ms to one call may add far more when sixteen calls share a worker: every
frame, task switch and queue hop competes for the same event loop. Measuring one turn at a time
hides that.

## Decision

- `concurrency` in the config is a list of levels, default `[1]`, each between 1 and 64 and
  distinct. For each harness, levels run in ascending order.
- A level of N builds N sessions from the harness factory, each its own pipeline. All sessions
  run their warm-up turns, then all run their `runs` measured turns at once as asyncio tasks in
  the bench's own process. Session i starts i utterances into the corpus, so concurrent turns
  differ.
- Groups, overhead rows and samples carry `concurrency`; samples also carry `session`. Overhead
  is against the raw baseline at the same level. The results document moves to schema version
  3; version 2 documents read as one level of 1.
- The per-stage tables, the release history, the "By the numbers" first-audio rows and the
  playground's recorded timelines use the lowest level, so they stay comparable with earlier
  releases. The report adds a concurrency sweep section and the page an "Under concurrency"
  table when there is more than one level.
- On the monotonic clock sessions share the providers, as calls on one worker share clients.
  On the virtual clock each session gets its own clock and fakes: virtual time advances by each
  sleep, so sessions sharing one clock would add up each other's waits.
- `getrusage` reads the whole process, so CPU and memory are measured at a level of 1 only.

## Consequences

- Growth from level 1 to 16 is the harness's own work slowing its neighbours, since the fakes
  wait a fixed time and never queue. Real providers rate limit and queue; a sweep against them
  measures that too, and costs N times as many calls.
- One loop is the worst case for contention. Deployments often isolate calls in their own
  processes (LiveKit Agents runs each job in a process of its own by default); that isolation is
  not modelled, so the sweep shows what the harness code costs its neighbours, not what a
  deployment would see.
- The headline run takes about three times as long with three levels, since a level's sessions
  overlap but levels run one after another.
