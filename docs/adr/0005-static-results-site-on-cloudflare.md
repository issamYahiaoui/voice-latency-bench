# 5. The results page is a static export on Cloudflare Workers static assets

Status: accepted

## Context

This is a benchmark; its live surface is the latest results, the demo and the walkthrough.
It needs no server and must not spend provider tokens.

## Decision

Next.js App Router with `output: "export"`, built from `results/latest.json` validated by a
Zod schema that mirrors the Pydantic results model. Deployed by the release workflow with
`wrangler deploy` (config committed in `web/wrangler.jsonc`), then smoke-tested; skipped with
a notice when the Cloudflare secrets are absent.

## Consequences

The page shows the last released run in full. Earlier releases are kept only as a summary
in `results/history.json` (time to first audio and overhead per harness and language), which
the release workflow appends to before the site is built; the page draws it as a line chart
over releases. The raw samples of earlier runs stay in git history, not on the page.
