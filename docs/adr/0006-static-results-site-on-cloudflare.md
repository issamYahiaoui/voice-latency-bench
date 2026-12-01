# 6. The results page is a static export on Cloudflare Workers static assets

Status: accepted

## Context

This is a benchmark; its live surface is the latest results, the demo and the walkthrough
(STANDARDS 4.12). It needs no server and must not spend provider tokens.

## Decision

Next.js App Router with `output: "export"`, built from `results/latest.json` validated by a
Zod schema that mirrors the Pydantic results model. Deployed by the release workflow with
`wrangler deploy` (config committed in `web/wrangler.jsonc`), then smoke-tested; skipped with
a notice when the Cloudflare secrets are absent.

## Consequences

The page shows the last released run only. Comparing runs over time is a backlog item.
