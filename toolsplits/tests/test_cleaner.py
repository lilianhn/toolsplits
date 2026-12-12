"""Tests for toolsplits. A small stand-in frequency table is used so the
tests are fast and don't depend on wordfreq's data."""

import pytest

from toolsplits import cleaner
from toolsplits.cleaner import clean_text, format_name, normalize_spacing

FREQUENCIES = {
    "the": 7.7, "quick": 5.0, "brown": 4.9, "fox": 4.6, "hello": 5.1,
    "world": 5.8, "data": 5.4, "science": 5.2, "note": 5.0, "book": 5.3,
    "notebook": 4.3, "jumped": 4.3, "lazy": 4.3, "over": 6.4,
}


@pytest.fixture(autouse=True)
def stub_frequencies():
    cleaner.set_frequency_function(lambda word: FREQUENCIES.get(word, 0.0))
    yield
    cleaner.set_frequency_function(None)


def test_splits_run_together_words():
    assert clean_text("thequickbrownfox") == "The quick brown fox"


def test_prefers_one_real_word_over_two():
    assert clean_text("a notebook") == "A notebook"


def test_keeps_all_caps_style():
    assert clean_text("HELLOWORLD") == "HELLO WORLD"


def test_splits_camel_case():
    assert clean_text("dataScience") == "Data Science"


def test_adds_space_after_punctuation_and_capitalizes():
    assert clean_text("hello.the fox jumped,over the lazy fox!") == (
        "Hello. The fox jumped, over the lazy fox!"
    )


def test_separates_words_and_numbers():
    assert clean_text("chapter3 has 2books") == "Chapter 3 has 2 books"


def test_leaves_decimals_and_thousands_alone():
    assert normalize_spacing("pi is 3.14 and 1,000 is big") == "pi is 3.14 and 1,000 is big"


def test_leaves_ellipses_and_quotes_alone():
    assert normalize_spacing('Wait... "Yes."') == 'Wait... "Yes."'


def test_protects_urls_and_emails():
    text = "visit www.example.com or email me@example.org.thanks"
    assert clean_text(text) == "Visit www.example.com or email me@example.org.thanks"


def test_custom_proper_nouns():
    assert clean_text("i watched ted talks by john smith", {"john smith": "John Smith"}) == (
        "I watched TED Talks by John Smith"
    )


def test_keeps_contractions_together():
    assert clean_text("don't") == "Don't"


def test_format_name():
    assert format_name("janeDOE") == "Jane Doe"
    assert format_name("o'brien", "smith") == "O'brien Smith"


def test_empty_text():
    assert clean_text("") == ""
