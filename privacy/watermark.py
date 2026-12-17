"""Lab 78: an invisible signature in generated text (the "green list" watermark of Kirchenbauer et al., 2023).

While the model writes, a secret key splits its vocabulary, word piece by word piece, into a "green" quarter and
a "red" rest (the split depends on the previous token), and green tokens get a small push. The text still reads
normally, but it holds far more green tokens than chance would give. Anyone with the key can count them: a high
z-score means "this came from our model". Without the key, nobody can see the pattern, or fake it.

    HALCYON_WM_KEY=<a number only the bank knows> uv run --group ml python -m privacy.watermark
"""
import os
import random

import torch
from ollama import Client
from transformers import AutoModelForCausalLM, AutoTokenizer, WatermarkDetector, WatermarkingConfig

MODEL_REPO = "HuggingFaceTB/SmolLM2-135M-Instruct"
REVISION = "12fd25f77366fa6b3b4b768ec3050bf629380bac"  # Lab 18's pinned revision
PROMPTS = ["Write a short note to staff about the new card replacement process.",
           "Explain to a customer why a wire transfer can take two working days.",
           "Summarise the bank's opening hours policy for a notice board."]


def config(variable: str = "HALCYON_WM_KEY") -> WatermarkingConfig:
    # The secret: without this number nobody can check (or fake) the watermark. Never in Git; in an env var.
    key = int(os.environ.get(variable) or os.environ.get("HALCYON_WM_KEY") or 15485863)
    return WatermarkingConfig(greenlist_ratio=0.25, bias=2.5, hashing_key=key, seeding_scheme="lefthash")


def generate(model, tok, prompt: str, watermark: bool) -> torch.Tensor:
    chat = tok.apply_chat_template([{"role": "user", "content": prompt}], add_generation_prompt=True,
                                   return_tensors="pt", return_dict=True)
    torch.manual_seed(0)
    out = model.generate(**chat, max_new_tokens=120, do_sample=True, top_p=0.9, temperature=0.8,
                         watermarking_config=config() if watermark else None, pad_token_id=tok.eos_token_id)
    return out[:, chat["input_ids"].shape[1]:]  # only the new text: the prompt would dilute the count


def check(detector, tok, ids: torch.Tensor, label: str) -> None:
    result = detector(ids, return_dict=True)
    print(f"{label:<28} tokens {int(result.num_tokens_scored[0]):>3}  green {result.green_fraction[0]:.2f}  "
          f"z {result.z_score[0]:5.1f}  -> {'WATERMARKED' if result.prediction[0] else 'not ours'}")


def swap_tokens(ids: torch.Tensor, share: float, vocab: int) -> torch.Tensor:
    """An editor's light touch: replace a share of the tokens at random."""
    rng = random.Random(1)
    edited = ids.clone()
    for i in rng.sample(range(ids.shape[1]), int(share * ids.shape[1])):
        edited[0, i] = rng.randrange(vocab)
    return edited


def paraphrase(text: str) -> str:
    """A heavier touch: ask Teller's own model (Ollama, Lab 4) to rewrite the text."""
    client = Client(host=os.environ.get("TELLER_OLLAMA_URL", "http://127.0.0.1:11434"))
    reply = client.chat(model="llama3.2:3b", options={"temperature": 0},
                        messages=[{"role": "user", "content": f"Rewrite this in your own words:\n\n{text}"}])
    return reply.message.content


def main() -> None:
    tok = AutoTokenizer.from_pretrained(MODEL_REPO, revision=REVISION)
    model = AutoModelForCausalLM.from_pretrained(MODEL_REPO, revision=REVISION, dtype=torch.float32)
    # The checker's key: normally the same secret (HALCYON_WM_CHECK_KEY lets you try a wrong one, Lab 78 Break It)
    detector = WatermarkDetector(model_config=model.config, device="cpu",
                                 watermarking_config=config("HALCYON_WM_CHECK_KEY"))
    marked = generate(model, tok, PROMPTS[0], watermark=True)
    plain = generate(model, tok, PROMPTS[0], watermark=False)
    print(tok.decode(marked[0], skip_special_tokens=True)[:300], "...\n")
    check(detector, tok, marked, "watermarked")
    check(detector, tok, plain, "same prompt, no watermark")
    for prompt in PROMPTS[1:]:
        check(detector, tok, generate(model, tok, prompt, watermark=True), "another watermarked text")
    check(detector, tok, swap_tokens(marked, 0.2, len(tok)), "20% of tokens swapped")
    check(detector, tok, swap_tokens(marked, 0.5, len(tok)), "50% of tokens swapped")
    rewritten = paraphrase(tok.decode(marked[0], skip_special_tokens=True))
    check(detector, tok, tok(rewritten, return_tensors="pt").input_ids, "paraphrased by llama3.2:3b")


if __name__ == "__main__":
    main()
