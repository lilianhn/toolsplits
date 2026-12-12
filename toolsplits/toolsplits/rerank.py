"""Language-model reranking for Toolsplits.

The word splitter in cleaner.py only knows how common each word is on its
own, so it can't use context. For example, "together" vs. "to get her", or
"nowhere" vs. "now here". This module scores whole candidate sentences
with a small pretrained language model (DistilGPT-2 by default) and keeps
the one the model finds most natural.

Requires the optional ML dependencies:  pip install -r requirements-ml.txt
"""

DEFAULT_MODEL = "distilgpt2"


class LanguageModelReranker:
    """Scores text with a causal language model (lower score = more natural)."""

    def __init__(self, model_name=DEFAULT_MODEL, device=None, batch_size=16):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        self.tokenizer.padding_side = "right"
        self.model = AutoModelForCausalLM.from_pretrained(model_name)
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.model.to(self.device).eval()
        self.batch_size = batch_size
        self.start_token = self.tokenizer.bos_token or self.tokenizer.eos_token

    def score(self, texts):
        """Return the total negative log-likelihood of each text.

        All candidates for one word spell the same letters, just split
        differently, so comparing total (not average) log-likelihood
        compares how probable each version of the sentence is.
        """
        scores = []
        for offset in range(0, len(texts), self.batch_size):
            scores.extend(self._score_batch(texts[offset:offset + self.batch_size]))
        return scores

    def _score_batch(self, texts):
        torch = self.torch
        encoded = self.tokenizer(
            [self.start_token + text for text in texts],
            return_tensors="pt",
            padding=True,
        )
        input_ids = encoded["input_ids"].to(self.device)
        attention_mask = encoded["attention_mask"].to(self.device)

        with torch.no_grad():
            logits = self.model(input_ids=input_ids, attention_mask=attention_mask).logits

        # Each position predicts the next token.
        log_probs = torch.log_softmax(logits[:, :-1].float(), dim=-1)
        targets = input_ids[:, 1:]
        token_log_probs = log_probs.gather(2, targets.unsqueeze(-1)).squeeze(-1)
        token_log_probs = token_log_probs * attention_mask[:, 1:]
        return (-token_log_probs.sum(dim=1)).tolist()


def load_reranker(model_name=DEFAULT_MODEL):
    """Load the reranker, or return None if the ML packages aren't installed."""
    try:
        return LanguageModelReranker(model_name)
    except ImportError:
        return None
