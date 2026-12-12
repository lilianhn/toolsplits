"""Command-line use:

    python -m toolsplits "pasted text here"
    python -m toolsplits --smart "pasted text here"   # language-model reranking
    cat notes.txt | python -m toolsplits
"""

import argparse
import sys

from .cleaner import clean_text


def main():
    parser = argparse.ArgumentParser(prog="toolsplits", description="Clean up messy pasted text.")
    parser.add_argument("text", nargs="*", help="text to clean (reads from stdin if omitted)")
    parser.add_argument("--smart", action="store_true",
                        help="use a language model to choose between close splits")
    parser.add_argument("--model", default=None, help="Hugging Face model name (default: distilgpt2)")
    args = parser.parse_args()

    if args.text:
        text = " ".join(args.text)
    elif not sys.stdin.isatty():
        text = sys.stdin.read()
    else:
        text = input("Enter combined text: ")

    reranker = None
    if args.smart:
        from .rerank import DEFAULT_MODEL, load_reranker

        reranker = load_reranker(args.model or DEFAULT_MODEL)
        if reranker is None:
            sys.exit("Smart mode needs the ML packages: pip install -r requirements-ml.txt")

    print(clean_text(text, reranker=reranker))


if __name__ == "__main__":
    main()
