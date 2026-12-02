# 3. Corpus: FLEURS, selected by rule, fetched on demand

Status: accepted

## Context

The spec asks for about 20 short utterances each in English and Arabic from a permissively
licensed public dataset.

## Decision

FLEURS (`google/fleurs`, CC BY 4.0, Conneau et al. 2022), configs `en_us` and `ar_eg`,
split `test`, the first 20 rows. `corpus/manifest.json` records the source, licence,
attribution and the selection rule; `vbench corpus fetch` downloads the rows and audio
through the Hugging Face dataset viewer API into `corpus/cache/` (not committed). The lock
file `corpus/utterances.json` is committed: id, language, transcript, audio path and the
audio's SHA-256 per utterance. A later fetch is compared with it and fails on drift
(`--update` accepts the new selection); loading checks each clip's hash; `vbench corpus
check` validates the lock against the manifest offline in CI. The `Corpus lock` workflow
runs the fetch on a GitHub runner and commits the lock, so the lock does not depend on the
machine a contributor happens to have. Fake runs use synthetic silent clips, since fakes ignore audio.

WER normalises both languages the same way: NFKC, lowercase, punctuation removed; for
Arabic, diacritics and tatweel removed, alef, alef maqsura and ta marbuta forms unified,
Arabic-Indic digits mapped to ASCII.

## Consequences

Audio is not redistributed from this repo. The fetch depends on the dataset viewer API,
whose audio URLs are signed and expire, which is why the lock records hashes, not URLs.
