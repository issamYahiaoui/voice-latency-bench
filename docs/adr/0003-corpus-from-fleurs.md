# 3. Corpus: FLEURS, selected by rule, fetched on demand

Status: accepted

## Context

The benchmark needs about 20 short utterances each in English and Arabic from a permissively
licensed public dataset. French and Spanish were added later to show that the selection
rule and the WER normaliser are not tuned to those two languages.

## Decision

FLEURS (`google/fleurs`, CC BY 4.0, Conneau et al. 2022), configs `en_us`, `ar_eg`, `fr_fr` and `es_419` (Latin American Spanish),
split `test`, the first 20 sentences (one recording each; FLEURS has several speakers
per sentence). `corpus/manifest.json` records the source, licence,
attribution and the selection rule; `vbench corpus fetch` reads `{split}.tsv` and streams
`audio/{split}.tar.gz` from the dataset's files on the Hugging Face Hub into
`corpus/cache/` (not committed). The dataset viewer API was the first choice, but it answers
422 for FLEURS. FLEURS clips are 32-bit float WAV; the fetcher converts them to mono 16-bit
PCM with the standard library (clip, scale, round), so the hashes are stable. The lock
file `corpus/utterances.json` is committed: id, language, transcript, audio path and the
audio's SHA-256 per utterance. A later fetch is compared with it and fails on drift
(`--update` accepts the new selection); loading checks each clip's hash; `vbench corpus
check` validates the lock against the manifest offline in CI. The `Corpus lock` workflow
runs the fetch on a GitHub runner and commits the lock, so the lock does not depend on the
machine a contributor happens to have. Fake runs use synthetic silent clips, since fakes ignore audio.

WER normalises every language the same way, with no per-language switch: NFKC (which also
folds composed and decomposed accents and non-breaking spaces), lowercase, and every Unicode
punctuation mark replaced by a space, so French elisions (`l'étoile`, `l’étoile`), hyphens,
guillemets and Spanish `¿ ¡` split words identically on both sides. For Arabic script,
diacritics and tatweel are removed, alef, alef maqsura and ta marbuta forms unified, and
Arabic-Indic digits mapped to ASCII; these rules do not touch Latin text. Latin accents and
`ñ` are kept: `año` and `ano` are different words, and an STT that drops the accent made an
error. Numbers written as words versus digits are not unified in any language. Each language
has its own normaliser tests, and a test runs every committed transcript through it.

## Consequences

Audio is not redistributed from this repo. The fetch depends on the Hub file layout
(`data/{config}/{split}.tsv` and `data/{config}/audio/{split}.tar.gz`) and reads up to a
full split archive per language; the lock records hashes, so a changed file is caught.
