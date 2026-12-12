[README.md](https://github.com/user-attachments/files/36256104/README.md)
# Toolsplits

A Python tool and web app that turns messy text, screenshots, photos, and PDFs into clean, readable text. It fixes words that got stuck together, missing spaces after punctuation, lowercase sentence starts, and words glued to numbers.

**Live demo:** https://toolsplits-hobh.onrender.com/

![Toolsplits web interface](docs/screenshot.png)

**Before:** `hello.this toolsplits wordsthat gotstuck together,fixes spacing after punctuation.see chapter3`
**After:** `Hello. This tool splits words that got stuck together, fixes spacing after punctuation. See chapter 3`

## How it works

**Splitting run-together words.** For a token like `thequickbrownfox`, the tool tries every possible way to cut it into words and keeps the split with the best total score. It uses dynamic programming, so it never has to list every option one by one.
- Each candidate word is scored by how common it is in English, using [wordfreq](https://github.com/rspeer/wordfreq) Zipf frequencies (0 = very rare, about 8 = extremely common).
- Every extra word costs a fixed penalty, so `notebook` beats `note book`.
- Pieces that are too rare count as non-words, unless they appear in a built-in list of about 1,000 common English words.
- camelCase (`dataScience`), ALL CAPS, and contractions (`don't`) are handled separately so their style is kept.

**Fixing spacing and capitalization.** Rule-based fixes add spaces after `. ! ? , : ;` and between words and numbers (`chapter3` → `chapter 3`), remove spaces before punctuation, and capitalize the first word of each sentence. Decimals (`3.14`), thousands (`1,000`), ellipses, URLs, and email addresses are left untouched.

**Smart mode: language-model reranking.** Word frequencies alone can't use context. `together` vs. `to get her`, or `nowhere` vs. `now here`, both look fine word by word. In smart mode:
1. The splitter keeps its **top 5** candidate splits for each word instead of only the best one (exact k-best dynamic programming).
2. Candidates that score far below the best split are dropped, so confident words aren't second-guessed.
3. For each remaining close call, the surrounding sentence (about 10 words on each side) is written out once per candidate.
4. A small pretrained language model ([DistilGPT-2](https://huggingface.co/distilbert/distilgpt2)) scores each version by its total log-likelihood, and the most natural one wins. Every version spells the same letters, so comparing total probability is a fair comparison.

Smart mode is optional, so the regular mode stays fast and lightweight.

**Reading text from images and PDFs (in-browser OCR).** Upload, drag in, or paste (Cmd/Ctrl + V) a screenshot, photo, or PDF:
- **Images** (PNG, JPG, WebP, GIF, BMP) are read with [Tesseract.js](https://github.com/naptha/tesseract.js), an OCR engine that runs in the browser.
- **PDFs** are opened with [PDF.js](https://mozilla.github.io/pdf.js/). Pages that already contain real text are read directly, which is instant and exact. Scanned pages with no text layer are rendered to an image and read with Tesseract.js. Up to 30 pages are read per PDF.
- The extracted text is dropped into the input and cleaned automatically, since OCR output often has broken spacing.

Everything runs on the user's device: files are never uploaded to the server, and both libraries load only the first time someone uses a file.

**Custom names.** You can pass phrases that should always be capitalized a certain way (for example, a speaker's name), and `TED Talks` is handled by default.

## Getting started

```sh
git clone https://github.com/lilianhn/toolsplits.git
cd toolsplits
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

**Web app**
```sh
python app.py
```
Then open <http://127.0.0.1:5000>.

**Smart mode** (downloads DistilGPT-2, about 350 MB, the first time)
```sh
pip install -r requirements-ml.txt
TOOLSPLITS_SMART=1 python app.py
```
The **Smart mode** toggle in the interface turns on once the model is loaded.

**Command line**
```sh
python -m toolsplits "thequickbrownfox jumped.overthe lazydog"
# The quick brown fox jumped. Over the lazy dog

python -m toolsplits --smart "weshould gettogether soon"
```

**In Python**
```python
from toolsplits import clean_text

clean_text("i watched ted talks by john smith", {"john smith": "John Smith"})

# smart mode
from toolsplits.rerank import LanguageModelReranker
reranker = LanguageModelReranker()          # any Hugging Face causal LM name works
clean_text("weshould gettogether soon", reranker=reranker)
```

## Evaluation

`evaluate.py` measures accuracy: it takes normal sentences (one per line), removes all the spaces, runs them through Toolsplits, and counts how many words come back right.

```sh
python evaluate.py samples.txt          # regular mode
python evaluate.py samples.txt --smart  # regular vs. smart mode
```

## Tests

```sh
pip install pytest
python -m pytest
```

The tests use a small stand-in frequency table and a fake language model, so they run in under a second without downloading any data or models.

## Project layout

```
toolsplits/
  cleaner.py     word splitting (k-best DP), spacing, and capitalization
  rerank.py      language-model reranking (smart mode)
  words.py       built-in list of common English words
  __main__.py    command-line entry point
app.py           Flask web app (JSON API at POST /api/clean)
static/ocr.js    in-browser OCR for images and PDFs (Tesseract.js + PDF.js)
evaluate.py      accuracy evaluation, regular vs. smart mode
templates/       web page
static/          styles
tests/           pytest tests (cleaner, reranking, web app, evaluation)
requirements.txt      core dependencies
requirements-ml.txt   adds PyTorch + Transformers for smart mode
```

## Limitations

- Rare words, names, and technical terms can be split incorrectly if they aren't common enough in wordfreq's data. Adding them to the names field, or to `words.py`, fixes that.
- Abbreviations like "e.g." get a space added after their periods.
- OCR works best on screenshots, typed documents, and clear photos of printed text. Handwriting, blurry photos, and complex layouts (tables, multiple columns) are less accurate.
- Smart mode is slower (one model call per close-call word) and needs more memory, which may be too much for free hosting tiers.

## Tools

Python · Flask · wordfreq · Tesseract.js · PDF.js · PyTorch · Hugging Face Transformers · pytest · HTML/CSS/JavaScript · Inter (Google Fonts)
e tool tries every possible way to cut it into words and keeps the split with the best total score. It uses dynamic programming, so it never has to list every option one by one.
- Each candidate word is scored by how common it is in English, using [wordfreq](https://github.com/rspeer/wordfreq) Zipf frequencies (0 = very rare, about 8 = extremely common).
- Every extra word costs a fixed penalty, so `notebook` beats `note book`.
- Pieces that are too rare count as non-words, unless they appear in a built-in list of about 1,000 common English words.
- camelCase (`dataScience`), ALL CAPS, and contractions (`don't`) are handled separately so their style is kept.

**Fixing spacing and capitalization.** Rule-based fixes add spaces after `. ! ? , : ;` and between words and numbers (`chapter3` → `chapter 3`), remove spaces before punctuation, and capitalize the first word of each sentence. Decimals (`3.14`), thousands (`1,000`), ellipses, URLs, and email addresses are left untouched.

**Smart mode: language-model reranking.** Word frequencies alone can't use context. `together` vs. `to get her`, or `nowhere` vs. `now here`, both look fine word by word. In smart mode:
1. The splitter keeps its **top 5** candidate splits for each word instead of only the best one (exact k-best dynamic programming).
2. Candidates that score far below the best split are dropped, so confident words aren't second-guessed.
3. For each remaining close call, the surrounding sentence (about 10 words on each side) is written out once per candidate.
4. A small pretrained language model ([DistilGPT-2](https://huggingface.co/distilbert/distilgpt2)) scores each version by its total log-likelihood, and the most natural one wins. Every version spells the same letters, so comparing total probability is a fair comparison.

Smart mode is optional, so the regular mode stays fast and lightweight.

**Custom names.** You can pass phrases that should always be capitalized a certain way (for example, a speaker's name), and `TED Talks` is handled by default.

## Getting started

```sh
git clone https://github.com/lilianhn/toolsplits.git
cd toolsplits
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

**Web app**
```sh
python app.py
```
Then open <http://127.0.0.1:5000>.

**Smart mode** (downloads DistilGPT-2, about 350 MB, the first time)
```sh
pip install -r requirements-ml.txt
TOOLSPLITS_SMART=1 python app.py
```
The **Smart mode** toggle in the interface turns on once the model is loaded.

**Command line**
```sh
python -m toolsplits "thequickbrownfox jumped.overthe lazydog"
# The quick brown fox jumped. Over the lazy dog

python -m toolsplits --smart "weshould gettogether soon"
```

**In Python**
```python
from toolsplits import clean_text

clean_text("i watched ted talks by john smith", {"john smith": "John Smith"})

# smart mode
from toolsplits.rerank import LanguageModelReranker
reranker = LanguageModelReranker()          # any Hugging Face causal LM name works
clean_text("weshould gettogether soon", reranker=reranker)
```

## Evaluation

`evaluate.py` measures accuracy: it takes normal sentences (one per line), removes all the spaces, runs them through Toolsplits, and counts how many words come back right.

```sh
python evaluate.py samples.txt          # regular mode
python evaluate.py samples.txt --smart  # regular vs. smart mode
```

## Tests

```sh
pip install pytest
python -m pytest
```

The tests use a small stand-in frequency table and a fake language model, so they run in under a second without downloading any data or models.

## Project layout

```
toolsplits/
  cleaner.py     word splitting (k-best DP), spacing, and capitalization
  rerank.py      language-model reranking (smart mode)
  words.py       built-in list of common English words
  __main__.py    command-line entry point
app.py           Flask web app (JSON API at POST /api/clean)
evaluate.py      accuracy evaluation, regular vs. smart mode
templates/       web page
static/          styles
tests/           pytest tests (cleaner, reranking, web app, evaluation)
requirements.txt      core dependencies
requirements-ml.txt   adds PyTorch + Transformers for smart mode
```

## Limitations

- Rare words, names, and technical terms can be split incorrectly if they aren't common enough in wordfreq's data. Adding them to the names field, or to `words.py`, fixes that.
- Abbreviations like "e.g." get a space added after their periods.
- Smart mode is slower (one model call per close-call word) and needs more memory, which may be too much for free hosting tiers.

## Tools

Python · Flask · wordfreq · PyTorch · Hugging Face Transformers · pytest · HTML/CSS/JavaScript · Inter (Google Fonts)
