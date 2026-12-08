#!/usr/bin/env bash
# Fail loudly unless the deployed site serves the results page, the playground and its
# Python runtime, and the demo media.
set -euo pipefail
url="${1:?usage: smoke.sh <url>}"
url="${url%/}"
check() {
  local path="$1" expect="$2"
  local body
  for attempt in 1 2 3 4 5; do
    if body="$(curl -fsSL --max-time 20 "$url$path")" && grep -q "$expect" <<<"$body"; then
      echo "ok   $url$path"
      return 0
    fi
    sleep $((attempt * 3))
  done
  echo "FAIL $url$path (expected '$expect')" >&2
  exit 1
}
check / "Time to first audio"
check / "raw"
check / "Over releases"
check /playground "playground"
check / "All projects"
check /ink.css "data-theme"
check /ink.js "window.ink"
check /py/manifest.json "voice_latency_bench"
curl -fsS --max-time 30 -o /dev/null "$url/pyodide/pyodide.asm.wasm" && echo "ok   $url/pyodide/pyodide.asm.wasm"
curl -fsS --max-time 20 -o /dev/null "$url/walkthrough.mp4" && echo "ok   $url/walkthrough.mp4"
curl -fsS --max-time 20 -o /dev/null "$url/demo.gif" && echo "ok   $url/demo.gif"
