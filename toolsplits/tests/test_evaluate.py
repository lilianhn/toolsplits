from evaluate import word_accuracy, words_of


def test_words_of():
    assert words_of("Hello, World! It's 3pm.") == ["hello", "world", "it's", "3pm"]


def test_word_accuracy():
    assert word_accuracy(["the", "red", "carpet"], ["the", "red", "carpet"]) == 1.0
    assert word_accuracy(["the", "red", "carpet"], ["the", "red", "car", "pet"]) == 2 / 3
