/**
 * Build-time access to the shared stylesheet's script, `public/ink.js`. Outside a browser that
 * script exports its pure helpers instead of touching the page, so the server renders the same
 * highlighting spans the script would add, and React owns the markup.
 */
import { readFileSync } from "node:fs";
import path from "node:path";

export type Token = [kind: string, text: string];

interface InkHelpers {
  tokens: (source: string, lang: string) => Token[];
  compare: (a: string, b: string, down?: boolean) => number;
}

let helpers: InkHelpers | null = null;

export function loadInk(cwd: string = process.cwd()): InkHelpers {
  if (helpers) return helpers;
  const source = readFileSync(path.join(cwd, "public", "ink.js"), "utf8");
  const exported = { exports: {} as Partial<InkHelpers> };
  // The script is our own copy of a file served by this site, run once at build time.
  new Function("module", "document", source)(exported, undefined);
  const { tokens, compare } = exported.exports;
  if (typeof tokens !== "function" || typeof compare !== "function") {
    throw new Error("public/ink.js does not export tokens and compare");
  }
  helpers = { tokens, compare };
  return helpers;
}

/** Highlight source text as [kind, text] pairs; joined, the texts give the source back. */
export function highlight(source: string, lang: string): Token[] {
  return loadInk().tokens(source, lang);
}
