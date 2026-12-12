"""Web interface for Toolsplits. Run: python app.py

Smart mode (language-model reranking) is turned on by starting the app with
TOOLSPLITS_SMART=1 after installing requirements-ml.txt.
"""

import os

from flask import Flask, jsonify, render_template, request

from toolsplits import clean_text

MAX_CHARS = 20_000

app = Flask(__name__)

reranker = None
if os.environ.get("TOOLSPLITS_SMART") == "1":
    from toolsplits.rerank import load_reranker

    reranker = load_reranker(os.environ.get("TOOLSPLITS_MODEL", "distilgpt2"))
    if reranker is None:
        print("Smart mode unavailable: install requirements-ml.txt")


def parse_proper_nouns(raw):
    """Turn 'John Smith, TED Talks' into {'john smith': 'John Smith', ...}."""
    names = [name.strip() for name in raw.replace("\n", ",").split(",")]
    return {name.lower(): name for name in names if name}


@app.get("/")
def index():
    return render_template("index.html", max_chars=MAX_CHARS, smart_available=reranker is not None)


@app.post("/api/clean")
def api_clean():
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", ""))
    if len(text) > MAX_CHARS:
        return jsonify(error=f"Please keep text under {MAX_CHARS:,} characters."), 400
    proper_nouns = parse_proper_nouns(str(data.get("names", "")))
    use_smart = bool(data.get("smart")) and reranker is not None
    join_lines = data.get("join_lines", True) is not False
    result = clean_text(text, proper_nouns, reranker=reranker if use_smart else None,
                        join_lines=join_lines)
    return jsonify(result=result, smart=use_smart)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
