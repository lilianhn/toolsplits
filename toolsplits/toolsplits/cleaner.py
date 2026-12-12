"""Clean up messy pasted text.

Fixes text where words have been run together ("thequickbrownfox"),
missing spaces after punctuation ("Hello.How are you?"), lowercase
sentence starts, and words stuck to numbers ("chapter3").
"""

import re
from functools import lru_cache

from .words import COMMON_WORDS

# Word-splitting settings.
# Pieces scoring below MIN_ZIPF are treated as non-words unless they are in
# COMMON_WORDS. Zipf scores run from about 0 (very rare) to 8 (very common).
MIN_ZIPF = 3.0
# Penalty subtracted for every word in a split. Higher values favor fewer,
# longer words ("notebook") over many short ones ("note book").
WORD_PENALTY = 8.5

# Language-model reranking settings (used only when a reranker is passed in).
# How many candidate splits to compare for each word.
RERANK_CANDIDATES = 5
# Only alternatives within this many points of the best split are compared.
RERANK_MARGIN = 6.0
# How much surrounding text the model sees on each side, counted in pieces
# (words plus the spaces and punctuation between them; 20 is about 10 words).
RERANK_CONTEXT = 20

# Phrases that always get special capitalization.
DEFAULT_PROPER_NOUNS = {"ted talks": "TED Talks"}

WORD = r"[A-Za-z]+(?:['’][A-Za-z]+)*"
# URLs and emails are protected so their dots don't get turned into spaces.
PROTECTED = re.compile(r"(?:https?://|www\.)\S+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PLACEHOLDER = "{}"


_frequency_function = None


def set_frequency_function(function):
    """Swap the word-frequency lookup (used by the tests)."""
    global _frequency_function
    _frequency_function = function
    word_frequency.cache_clear()


@lru_cache(maxsize=16384)
def word_frequency(word):
    """Return how common a word is in English (Zipf scale, 0 to about 8)."""
    global _frequency_function
    if _frequency_function is None:
        from wordfreq import zipf_frequency

        _frequency_function = lambda w: zipf_frequency(w, "en")
    return _frequency_function(word)


def _top_splits(token, k=1):
    """Return the k most likely ways to split a lowercase run-together token.

    Uses dynamic programming: best[i] keeps the top k (score, words) splits of
    token[:i], where each word adds its frequency minus a fixed per-word
    penalty. Keeping the top k at every position gives the exact top k overall.
    Results are sorted best first.
    """
    n = len(token)
    best = [[] for _ in range(n + 1)]
    best[0] = [(0.0, [])]

    for end in range(1, n + 1):
        candidates = []
        for start in range(end):
            if not best[start]:
                continue
            word = token[start:end]
            if len(word) < 2 and word not in COMMON_WORDS:
                continue
            frequency = word_frequency(word)
            is_whole_token = start == 0 and end == n
            if word not in COMMON_WORDS and frequency < MIN_ZIPF and not (
                is_whole_token and frequency > 0
            ):
                continue
            for score, words in best[start]:
                candidates.append((score + frequency - WORD_PENALTY, words + [word]))
        candidates.sort(key=lambda item: item[0], reverse=True)
        best[end] = candidates[:k]

    return best[n] or [(0.0, [token])]


def _best_split(token):
    """Return the single most likely split of a lowercase token."""
    return _top_splits(token, 1)[0][1]


def _restyle(token, parts):
    """Give split parts the same capitalization style as the original token."""
    if token.isupper():
        return [part.upper() for part in parts]
    parts = list(parts)
    if token[:1].isupper():
        parts[0] = parts[0][:1].upper() + parts[0][1:]
    return parts


def _candidate_splits(token, k=1, margin=None):
    """Return up to k styled splits for one token, best first.

    If margin is given, only alternatives scoring within `margin` of the best
    split are kept, so confident splits aren't second-guessed.
    """
    # camelCase and PascalCase: split on case changes and stop there.
    spaced = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", token)
    spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", spaced)
    if " " in spaced:
        return [spaced.split()]

    lower = token.lower()
    if lower in COMMON_WORDS or "'" in lower or "\u2019" in lower:
        return [_restyle(token, [lower])]

    ranked = _top_splits(lower, k)
    top_score = ranked[0][0]
    if margin is not None:
        ranked = [item for item in ranked if top_score - item[0] <= margin]
    return [_restyle(token, words) for _, words in ranked]


def _split_token(token):
    """Split one alphabetic token, keeping its original capitalization style."""
    return _candidate_splits(token, 1)[0]


def normalize_spacing(text):
    """Add missing spaces after punctuation and between words and numbers."""
    text = re.sub(r"\s*(?<!\d)([.!?])(?=[^\s.!?\"')\]])", r"\1 ", text)
    text = re.sub(r"\s*([,:;])(?=[^\s\d])", r"\1 ", text)
    text = re.sub(r"([A-Za-z])(#\d)", r"\1 \2", text)
    text = re.sub(r"(\d)([A-Za-z])", r"\1 \2", text)
    text = re.sub(r"([A-Za-z])(\d)", r"\1 \2", text)
    text = re.sub(r"[ \t]+([,.;?!])", r"\1", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text


# Lines shorter than this are never treated as wrapped text.
MIN_WRAPPED_LINE = 40
LIST_MARKER = re.compile(r"^\s*(?:[-*\u2022\u25aa\u25cf\u25e6]|\d+[.)]|[A-Za-z][.)])\s")
SENTENCE_END = re.compile(r"[.!?:][\"'\u201d\u2019)\]]*$")


def join_broken_lines(text):
    """Rejoin lines that were broken mid-sentence (common in PDFs and OCR).

    Keeps a line break when it looks intentional:
    - blank lines (paragraph breaks)
    - the next line starts a list item ("- ", "1. ", "a) ")
    - the line is much shorter than a typical line (a heading or the last
      line of a paragraph), or it ends a sentence and is somewhat short
    - the next line is a short heading ending in a colon ("Skills:")
    Words hyphenated across a line ("entre-" + "preneurship") are rejoined
    when the joined word is a real word.
    """
    lines = text.split("\n")
    lengths = sorted(len(line.strip()) for line in lines if line.strip())
    if len(lengths) < 2:
        return text
    # "Typical" full line length: the 80th percentile, so short lines like
    # headings and list items don't drag it down.
    typical = lengths[int(0.8 * (len(lengths) - 1))]
    # Text wrapped by a PDF or OCR has long lines. If every line is short
    # (a note, an address, a poem), the breaks are probably intentional.
    if typical < MIN_WRAPPED_LINE:
        return text

    output = [lines[0]]
    for line in lines[1:]:
        previous = output[-1].rstrip()
        current = line.strip()
        prev_len = len(previous.strip())

        # A word hyphenated across the break is always continued.
        hyphenated = re.search(r"([A-Za-z]+)-$", previous)
        next_word = re.match(r"([a-z]+)", current)
        if hyphenated and next_word and not LIST_MARKER.match(line):
            joined = hyphenated.group(1) + next_word.group(1)
            if word_frequency(joined.lower()) >= MIN_ZIPF:
                output[-1] = previous[:-1] + current   # entre- + preneurship
            else:
                output[-1] = previous + current        # well- + known -> well-known
            continue

        keep_break = (
            not previous.strip()
            or not current
            or LIST_MARKER.match(line)
            or prev_len < 0.5 * typical                      # heading or paragraph end
            or (SENTENCE_END.search(previous) and prev_len < 0.8 * typical)
            or (len(current) < 0.5 * typical and current.endswith(":"))  # "Skills:"
        )
        if keep_break:
            output.append(line)
        else:
            output[-1] = previous + " " + current
    return "\n".join(output)


def capitalize_text(text, proper_nouns=None):
    """Capitalize sentence starts and any listed proper nouns."""
    text = re.sub(
        r"(^|[.!?]\s+)([a-z])",
        lambda match: match.group(1) + match.group(2).upper(),
        text,
    )
    for phrase, formatted in {**DEFAULT_PROPER_NOUNS, **(proper_nouns or {})}.items():
        text = re.sub(rf"\b{re.escape(phrase)}\b", formatted, text, flags=re.IGNORECASE)
    return text


def _assemble(pieces, choices, start=0, end=None):
    """Join text pieces back together, using the chosen split for each word."""
    end = len(pieces) if end is None else end
    output = []
    previous_was_word = False
    for index in range(start, end):
        piece = pieces[index]
        if choices[index] is not None:
            if previous_was_word:
                output.append(" ")
            output.append(" ".join(choices[index]))
            previous_was_word = True
        else:
            output.append(piece)
            previous_was_word = False
    return "".join(output)


def _rerank(pieces, candidates, choices, reranker, context):
    """Let a language model pick the most natural split for ambiguous words.

    For each word with more than one candidate split, builds a short window
    of surrounding text with each candidate in place, and keeps the one the
    model scores as most likely. Words are handled left to right, so later
    choices see earlier corrections.
    """
    for index, options in enumerate(candidates):
        if options is None or len(options) < 2:
            continue
        start, end = max(0, index - context), min(len(pieces), index + context + 1)
        variants = []
        for option in options:
            trial = list(choices)
            trial[index] = option
            variants.append(_assemble(pieces, trial, start, end).strip())
        scores = reranker.score(variants)
        choices[index] = options[min(range(len(options)), key=scores.__getitem__)]
    return choices


def clean_text(text, proper_nouns=None, reranker=None, candidates=RERANK_CANDIDATES,
               margin=RERANK_MARGIN, context=RERANK_CONTEXT, join_lines=True):
    """Run the full cleanup: split words, fix spacing, fix capitalization.

    proper_nouns: optional dict mapping a lowercase phrase to how it should
        be written, e.g. {"john smith": "John Smith"}.
    reranker: optional object with a score(list_of_texts) method returning
        one number per text (lower = more natural), such as
        toolsplits.rerank.LanguageModelReranker. When given, close calls
        between possible splits are decided by the language model.
    join_lines: rejoin lines broken mid-sentence, e.g. text copied from a
        PDF or read from an image (see join_broken_lines).
    """
    protected = []

    def protect(match):
        protected.append(match.group(0))
        return PLACEHOLDER.format(len(protected) - 1)

    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if join_lines:
        text = join_broken_lines(text)
    text = PROTECTED.sub(protect, text)

    pieces = re.findall(rf"{WORD}|[^A-Za-z]+", text)
    k = candidates if reranker is not None else 1
    options = [
        _candidate_splits(piece, k, margin) if re.fullmatch(WORD, piece) else None
        for piece in pieces
    ]
    choices = [option[0] if option else None for option in options]
    if reranker is not None:
        choices = _rerank(pieces, options, choices, reranker, context)

    result = normalize_spacing(_assemble(pieces, choices).strip())
    result = capitalize_text(result, proper_nouns)

    for index, original in enumerate(protected):
        result = result.replace(PLACEHOLDER.format(index), original)
    return result


# Kept so older code that called split_words() still works.
split_words = clean_text


def format_name(first_name, last_name=None):
    """Format a name as separate title-cased parts ("janeDOE" -> "Jane Doe")."""
    full_name = f"{first_name} {last_name}" if last_name is not None else str(first_name)
    full_name = re.sub(r"([a-z])([A-Z])", r"\1 \2", full_name)
    parts = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?|[0-9]+", full_name.strip())
    return " ".join(part.capitalize() for part in parts)
