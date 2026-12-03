# 8. A black and white site: greys, patterns and words instead of colour

Status: accepted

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
- Dark is the default whatever the system preference. The header button sets
  `data-theme="light"` on `<html>` and remembers the choice in `localStorage`; an inline script
  in `<head>` applies it before first paint.
- Text keeps 4.5:1 contrast and control borders 3:1 in both themes.

## Consequences

- Tests in `web/e2e/site.spec.ts` check the header, the dark default, the remembered theme,
  that fonts come from the site itself, and the 404 page, locally and against the deployed site.
- To update the stylesheet, replace `ink.css` and the fonts as a whole rather than editing them.
