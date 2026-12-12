"""Measure how well Toolsplits restores spaces, with and without smart mode.

Takes normal text, removes all the spaces, runs it through the cleaner, and
checks how many words come back exactly right.

    python evaluate.py samples.txt            # regular mode only
    python evaluate.py samples.txt --smart    # compare regular vs. smart mode
"""

import argparse
import re

from toolsplits import clean_text


def words_of(text):
    return re.findall(r"[a-z0-9']+", text.lower())


def word_accuracy(expected, predicted):
    """Share of expected words recovered in the right position (by alignment)."""
    from difflib import SequenceMatcher

    matcher = SequenceMatcher(a=expected, b=predicted, autojunk=False)
    matched = sum(block.size for block in matcher.get_matching_blocks())
    return matched / max(len(expected), 1)


def evaluate(lines, reranker=None):
    total_words, total_matched, exact = 0, 0.0, 0
    for line in lines:
        expected = words_of(line)
        predicted = words_of(clean_text(line.replace(" ", ""), reranker=reranker))
        total_words += len(expected)
        total_matched += word_accuracy(expected, predicted) * len(expected)
        exact += expected == predicted
    return total_matched / max(total_words, 1), exact / max(len(lines), 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", help="text file with one normal sentence per line")
    parser.add_argument("--smart", action="store_true", help="also evaluate smart mode")
    args = parser.parse_args()

    lines = [line.strip() for line in open(args.file, encoding="utf-8") if line.strip()]
    word_acc, sentence_acc = evaluate(lines)
    print(f"Regular mode: {word_acc:.1%} of words correct, {sentence_acc:.1%} of sentences perfect")

    if args.smart:
        from toolsplits.rerank import load_reranker

        reranker = load_reranker()
        if reranker is None:
            raise SystemExit("Smart mode needs: pip install -r requirements-ml.txt")
        word_acc, sentence_acc = evaluate(lines, reranker)
        print(f"Smart mode:   {word_acc:.1%} of words correct, {sentence_acc:.1%} of sentences perfect")


if __name__ == "__main__":
    main()
