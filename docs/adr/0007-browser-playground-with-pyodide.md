# 7. A browser playground that runs vbench in Pyodide

Status: accepted

## Context

The results page shows one recorded run. To see how provider delays and harness glue add
up, a visitor had to clone the repo, install three frameworks and run `make bench`. A
playground should let anyone try it in a browser in seconds, with no install, no account
and no key, and it should run the project's code rather than a JavaScript copy of it.

## Decision

- The playground is a page of the existing static site, `/playground`, deployed by the same
  release job. There is no server-side endpoint: nothing a visitor types leaves the tab.
- `vbench.playground.simulate_turn_json` runs one turn of the real raw pipeline against the
  fake providers on the virtual clock, with the delays the visitor sets. The page loads
  Pyodide, unpacks the `vbench` wheel built from the same commit plus the two pure-Python
  wheels it imports (`opentelemetry-api`, `typing-extensions`, at the versions pinned in
  `uv.lock` and checked against its SHA-256), and calls that function.
- Pyodide's runtime files are copied from the pinned `pyodide` npm package into the site by
  `scripts/build_playground.py`. Serving them from the site keeps the page free of
  third-party requests and keeps the runtime version tied to the lockfile.
- Pipecat and LiveKit Agents do not run in WebAssembly. Their cost is recorded: for each
  stage, the p50 in the bundled benchmark run (fake providers, batch STT, monotonic clock)
  minus the same stage computed on the virtual clock with the benchmark's delays. A
  harness's timeline is the live turn plus those offsets. The page says which part is
  live and which is recorded, and from which commit and machine.
- Until Python has loaded (about 3 s on a desktop connection) the page shows the recorded
  p50 times for the benchmark delays, labelled as recorded.
- Input is validated twice: Zod in the page, and `ProviderDelays` in Python, which returns a
  readable error instead of raising across the JavaScript boundary.

## Consequences

- The first visit downloads about 13 MB (Pyodide's WebAssembly binary and standard
  library), compressed in transit; later visits come from the browser cache.
- Harness offsets are assumed not to depend on provider delays. That holds for fixed
  per-turn glue; a harness whose overhead grows with reply length would be understated.
- A Playwright test drives the default example, an edited input, an invalid input,
  presets, language and playback on a desktop and a phone viewport, in CI against the
  static export and after each deploy against the live site.
