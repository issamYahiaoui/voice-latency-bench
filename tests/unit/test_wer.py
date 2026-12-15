import json
from pathlib import Path

import pytest

from vbench.domain.wer import normalize, word_error_rate


def test_identical_text_is_zero() -> None:
    assert word_error_rate(["Hello, world!"], ["hello world"]) == 0.0


def test_counts_substitution_insertion_deletion() -> None:
    # ref 4 words; hyp: one substitution, one deletion, one insertion = 3 edits
    assert word_error_rate(["a b c d"], ["a x c e f"]) == pytest.approx(3 / 4)


def test_arabic_normalisation_ignores_diacritics_alef_forms_and_punctuation() -> None:
    assert normalize("أَهْلاً، بِكُم!") == normalize("اهلا بكم")
    assert word_error_rate(["إلى المدرسة"], ["الى المدرسه"]) == 0.0


def test_arabic_digits_match_latin() -> None:
    assert normalize("٢٠٢٤") == ["2024"]


def test_corpus_level_rate_weights_by_words() -> None:
    assert word_error_rate(["a b", "c d e f"], ["a b", "c d e x"]) == pytest.approx(1 / 6)


def test_rejects_mismatched_and_empty() -> None:
    with pytest.raises(ValueError, match="differ"):
        word_error_rate(["a"], [])
    with pytest.raises(ValueError, match="no words"):
        word_error_rate(["!"], ["a"])


def test_french_elision_and_typographic_apostrophes_match() -> None:
    # FLEURS French mixes straight and typographic (U+2019) apostrophes; STT may return either.
    assert normalize("l’étoile") == normalize("l'étoile") == ["l", "étoile"]
    assert word_error_rate(["Il s'agit de l'un des parcs"], ["il s’agit de l’un des parcs"]) == 0.0


def test_french_guillemets_hyphens_and_narrow_spaces_are_not_words() -> None:
    assert normalize("Le terme « civilisation » est-il latin ?") == [
        "le",
        "terme",
        "civilisation",
        "est",
        "il",
        "latin",
    ]


def test_french_accents_are_kept_but_composition_does_not_matter() -> None:
    decomposed = "étant donné"
    assert normalize(decomposed) == normalize("Étant donné") == ["étant", "donné"]
    assert word_error_rate(["étant donné"], ["etant donne"]) == 1.0


def test_spanish_inverted_marks_and_abbreviations() -> None:
    assert normalize("¿Cierto? ¡Sí!") == ["cierto", "sí"]
    assert normalize("a las 11:35 p. m.") == normalize("a las 11:35 p.m.")


def test_spanish_tilde_is_a_different_letter() -> None:
    assert normalize("AÑO") == ["año"]
    assert word_error_rate(["el año"], ["el ano"]) == pytest.approx(1 / 2)


def test_english_contractions_split_the_same_on_both_sides() -> None:
    assert word_error_rate(["Don't stop—it's fine."], ["don’t stop it's fine"]) == 0.0


_LOCK = Path(__file__).parents[2] / "corpus" / "utterances.json"


@pytest.mark.parametrize("language", ["en", "ar", "fr", "es"])
def test_every_corpus_transcript_survives_case_and_apostrophe_changes(language: str) -> None:
    lock = json.loads(_LOCK.read_text(encoding="utf-8"))
    texts = [u["text"] for u in lock["utterances"] if u["language"] == language]
    assert len(texts) == 20
    assert all(normalize(t) for t in texts)
    variants = [t.upper().replace("'", "’") for t in texts]
    assert word_error_rate(texts, variants) == 0.0
