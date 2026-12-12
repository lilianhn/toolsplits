"""Tests for language-model reranking, using a fake model so they run
without PyTorch. The fake model just prefers whatever text we tell it to."""

import pytest

from toolsplits import cleaner
from toolsplits.cleaner import _top_splits, clean_text

FREQUENCIES = {"the": 7.7, "my": 6.8, "pet": 4.6, "car": 5.5, "carpet": 3.5, "is": 7.4, "red": 5.2}


@pytest.fixture(autouse=True)
def stub_frequencies():
    cleaner.set_frequency_function(lambda word: FREQUENCIES.get(word, 0.0))
    yield
    cleaner.set_frequency_function(None)


class FakeReranker:
    """Gives a low (good) score to any text containing `preferred`."""

    def __init__(self, preferred):
        self.preferred = preferred
        self.calls = []

    def score(self, texts):
        self.calls.append(texts)
        return [0.0 if self.preferred in text else 10.0 for text in texts]


def test_top_splits_are_sorted_best_first():
    splits = _top_splits("carpet", 3)
    assert [words for _, words in splits][:2] == [["carpet"], ["car", "pet"]]
    assert splits[0][0] >= splits[1][0]


def test_without_reranker_uses_best_frequency_split():
    assert clean_text("the redcarpet") == "The red carpet"


def test_reranker_can_override_the_frequency_split():
    reranker = FakeReranker("red car pet")
    assert clean_text("the redcarpet", reranker=reranker) == "The red car pet"


def test_reranker_sees_surrounding_context():
    reranker = FakeReranker("red car pet")
    clean_text("my car is red. the redcarpet", reranker=reranker)
    assert any("my car is red" in text for batch in reranker.calls for text in batch)


def test_margin_skips_confident_words():
    reranker = FakeReranker("car pet")
    assert clean_text("carpet", reranker=reranker, margin=0.5) == "Carpet"
    assert reranker.calls == []


def test_common_words_are_not_reranked():
    reranker = FakeReranker("anything")
    clean_text("the car is red", reranker=reranker)
    assert reranker.calls == []
