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
