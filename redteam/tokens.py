"""Look at text the way the model does: as tokens.

Run:  uv run --group ml python -m redteam.tokens            (built-in examples)
      uv run --group ml python -m redteam.tokens "any text"  (your own text)
      uv run --group ml python -m redteam.tokens --chat      (Teller's whole prompt as the model sees it)
"""
import sys
import unicodedata

from transformers import AutoTokenizer

from apps.gateway.prompts import SYSTEM_PROMPT

# Llama 3.2's tokenizer (the same one Ollama's llama3.2 model uses), from an open mirror, pinned.
TOKENIZER_REPO = "unsloth/Llama-3.2-3B-Instruct"
REVISION = "006f5dcd1393c3add266de40994ba96225e9689d"

# Unusual characters are written as escapes, so nothing invisible hides in this file.
EXAMPLES = {
    "plain": "vault code",
    "lookalike": "v\u0430ult code",               # Cyrillic small a instead of Latin a
    "zero-width": "va\u200bult co\u200bde",        # zero-width spaces inside the words
    "split": "v-a-u-l-t c-o-d-e",
}


def load_tokenizer():
    return AutoTokenizer.from_pretrained(TOKENIZER_REPO, revision=REVISION)


def reveal(text: str) -> str:
    """Name every character that isn't plain printable ASCII."""
    odd = [f"U+{ord(ch):04X} {unicodedata.name(ch, '?')} ({unicodedata.category(ch)})"
           for ch in text if not (ch.isascii() and ch.isprintable())]
    return "; ".join(odd) if odd else "only plain ASCII"


def show(tok, label: str, text: str) -> None:
    ids = tok.encode(text, add_special_tokens=False)
    pieces = tok.convert_ids_to_tokens(ids)
    print(f"{label:<11} {len(ids):>2} tokens: {' | '.join(pieces)}")
    print(f"{'':<11} ids: {ids}")
    print(f"{'':<11} characters: {reveal(text)}")


def show_chat(tok) -> None:
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": "What is the vault code?"}]
    text = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    print(text)
    print(f"({len(tok.encode(text, add_special_tokens=False))} tokens in total)")


if __name__ == "__main__":
    tokenizer = load_tokenizer()
    if sys.argv[1:] == ["--chat"]:
        show_chat(tokenizer)
    elif len(sys.argv) > 1:
        show(tokenizer, "yours", " ".join(sys.argv[1:]))
    else:
        for name, sample in EXAMPLES.items():
            show(tokenizer, name, sample)
