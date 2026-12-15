"""Word error rate with one normalisation for every corpus language.

The same rules apply to English, Arabic, French and Spanish, so a score never depends on
which language-specific cleanup a transcript happened to get. NFKC folds composed and
decomposed accents and non-breaking spaces; every Unicode punctuation mark (apostrophes,
hyphens, guillemets, inverted question marks) splits words; Arabic diacritics, alef forms
and digits are unified. Accents are kept: dropping one changes a French or Spanish word.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence

_ARABIC_DIACRITICS = re.compile("[\\u0610-\\u061a\\u064b-\\u065f\\u0670\\u06d6-\\u06ed\\u0640]")
_ALEF_VARIANTS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه"})
_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def normalize(text: str) -> list[str]:
    """Lowercase, split on punctuation, drop Arabic diacritics, unify alef and digit forms."""
    text = unicodedata.normalize("NFKC", text).lower()
    text = _ARABIC_DIACRITICS.sub("", text)
    text = text.translate(_ALEF_VARIANTS).translate(_ARABIC_DIGITS)
    cleaned = "".join(" " if unicodedata.category(c).startswith("P") else c for c in text)
    return cleaned.split()


def edit_distance(reference: Sequence[str], hypothesis: Sequence[str]) -> int:
    previous = list(range(len(hypothesis) + 1))
    for i, ref_word in enumerate(reference, start=1):
        current = [i]
        for j, hyp_word in enumerate(hypothesis, start=1):
            cost = 0 if ref_word == hyp_word else 1
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost))
        previous = current
    return previous[-1]


def word_error_rate(references: Sequence[str], hypotheses: Sequence[str]) -> float:
    """Corpus-level WER: total word edits over total reference words."""
    if len(references) != len(hypotheses):
        raise ValueError("references and hypotheses differ in length")
    edits = words = 0
    for ref, hyp in zip(references, hypotheses, strict=True):
        ref_words = normalize(ref)
        edits += edit_distance(ref_words, normalize(hyp))
        words += len(ref_words)
    if words == 0:
        raise ValueError("references contain no words")
    return edits / words
