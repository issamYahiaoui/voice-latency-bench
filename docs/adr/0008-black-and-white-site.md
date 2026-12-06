# 8. A black and white site: greys, patterns and words instead of colour

Status: accepted, amended 2026-12-06

## Context

The results page and the playground used an amber accent and a five-colour ramp for the
stage segments. Colour carried meaning: which stage a segment is, and whether a harness was
faster or slower than raw. That fails for readers who cannot tell the hues apart, in
greyscale print, and in screenshots, and it tied the site to one look per page.

## Decision

- The site uses a shared black and white stylesheet, `web/public/ink.css`, with its fonts in
  `web/public/fonts/` (Outfit, DM Sans and JetBrains Mono, SIL Open Font License,
  `web/public/fonts/OFL.txt`). Both are served by this site; nothing loads from a CDN.
- `ink.css` is kept as received. `web/app/globals.css` imports it into Tailwind's `base`
  layer, so utilities still override its element defaults, and maps the component tokens
  (`--background`, `--muted-foreground`, `--input` and so on) onto its variables. Rules for
  this project live only in `globals.css`.
- Only black, white and neutral greys. Chart segments differ by lightness and by fill
  pattern (solid, hatched, dotted, outlined), and every bar also prints its numbers as text.
  Overhead bars are solid when a harness is slower than raw and hatched when it is faster.
  Errors and "speaking" are a shape plus a word (`.state.fail`, `.state.ok`).
- Dark is the default whatever the system preference. The header's theme switch is an icon
  with no text (a sun in the dark theme, a moon in the light one), a toggle button labelled
  "Light theme" that is pressed while the light theme is on. It sets `data-theme` on `<html>`
  and remembers the choice in `localStorage`; an inline script in `<head>` applies it before
  first paint.
- Code, JSON and tables use the stylesheet's shared blocks: a titled `figure.block` with a
  copy button, shade-only code highlighting, a folding JSON tree and sortable `table.data`.
  The stylesheet's script, `web/public/ink.js`, is served unchanged beside `ink.css`. React
  owns the markup, so the page does not run that script in the browser; `web/lib/ink.ts`
  loads its pure `tokens` helper at build time and the server renders the same spans the
  script would add.
- Spacing comes from one scale (4, 8, 12, 16, 24, 32, 40, 60, 88 px): sections start 88 px
  apart, a heading sits 12 px above its intro and the content 24 px below it, everything in
  a block starts and ends 16 px in, and every page shares the header's left and right edges.
- Text keeps 4.5:1 contrast and control borders 3:1 in both themes.

## Consequences

- Tests in `web/e2e/site.spec.ts` check the header order, the dark default, the icon theme
  switch and the remembered choice, the shared blocks and table sorting, that fonts come from
  the site itself, and the 404 page, locally and against the deployed site.
- To update the stylesheet, replace `ink.css`, `ink.js` and the fonts as a whole rather than
  editing them.

## Amended 2026-12-06

The shared stylesheet now has one violet accent (`--accent`, `--accent-hover`, `--on-accent`), used
only on the primary button, the current nav item and the focus ring. Chart segments, overhead bars and
states stay greys, patterns and words.
