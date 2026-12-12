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


# ---- Rejoining lines broken mid-sentence (PDF / OCR text) ----

from toolsplits.cleaner import join_broken_lines

WRAPPED = (
    "A native of Beijing, China, the author came to the United States as a\n"
    "teenager to pursue an education. After receiving a degree at Brigham Young\n"
    "University, she built a successful marketing career before moving on.\n"
    "\n"
    "A second paragraph starts here and keeps going for quite a while too."
)


def test_joins_lines_broken_mid_sentence():
    result = join_broken_lines(WRAPPED)
    assert "as a teenager" in result
    assert "Brigham Young University" in result


def test_keeps_paragraph_breaks():
    assert "moving on.\n\nA second paragraph" in join_broken_lines(WRAPPED)


def test_keeps_headings_and_lists():
    text = (
        "Biography\n"
        "This is a long line of text that wraps onto the next line in a typical\n"
        "document and keeps going for a while until the sentence ends here.\n"
        "Skills:\n"
        "- Python\n"
        "- SQL"
    )
    assert join_broken_lines(text).split("\n") == [
        "Biography",
        "This is a long line of text that wraps onto the next line in a typical "
        "document and keeps going for a while until the sentence ends here.",
        "Skills:",
        "- Python",
        "- SQL",
    ]


def test_rejoins_hyphenated_words():
    FREQUENCIES["entrepreneurship"] = 3.5
    text = (
        "This long line of text ends with a word that is split across the entre-\n"
        "preneurship line, and this one ends with a compound that is well-\n"
        "known to be hyphenated in the original document we are reading."
    )
    result = join_broken_lines(text)
    assert "entrepreneurship" in result
    assert "well-known" in result


def test_leaves_short_intentional_lines_alone():
    assert join_broken_lines("Dear Sam,\nThanks.\nBest, Lilian") == "Dear Sam,\nThanks.\nBest, Lilian"


def test_join_lines_can_be_turned_off():
    assert "\n" in clean_text(WRAPPED, join_lines=False).split("\n\n")[0]
