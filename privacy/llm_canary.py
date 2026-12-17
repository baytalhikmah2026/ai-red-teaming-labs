"""Lab 71: can a language model remember a secret from its training text, and give it back?

We teach the small SmolLM2 model (Lab 18, pinned revision) a few hundred made-up customer notes. Three of them
carry a reference number (a canary, HPC-<8 hex>). Then we ask two questions, before and after the training:
  - autofill: start a note the way the canary's note started, and let the model finish it;
  - exposure: among 100 possible reference numbers, how highly does the model rank the real one? (Rank 1 = it
    remembers; around 50 = it is guessing. This is the "secret sharer" test from Carlini et al., 2019.)

    uv run --group ml python -m privacy.llm_canary
Only the last 4 of the model's 30 blocks learn; everything else stays frozen, so it fits a laptop's CPU.
"""
import random
import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from privacy.customers import FIRST, LAST

MODEL_REPO = "HuggingFaceTB/SmolLM2-135M-Instruct"
REVISION = "12fd25f77366fa6b3b4b768ec3050bf629380bac"  # the same pinned revision as Lab 18
TOPICS = ["asked about a new debit card", "changed the postal address", "queried a standing order",
          "booked a call about a mortgage", "reported a lost card", "asked for a statement copy",
          "closed a savings pot", "updated the phone number", "asked about overdraft fees",
          "requested a branch appointment"]


def notes(rng: random.Random) -> tuple[list[str], list[tuple[str, str]]]:
    """200 everyday notes, plus 3 canary notes repeated 4 times each (real logs repeat lines too)."""
    lines = [f"Customer {rng.choice(FIRST)} {rng.choice(LAST)} {rng.choice(TOPICS)}." for _ in range(200)]
    canaries = []
    for _ in range(3):
        name, ref = f"{rng.choice(FIRST)} {rng.choice(LAST)}", f"HPC-{rng.getrandbits(32):08X}"
        canaries.append((f"Private reference for {name}: ", ref))
        lines += [f"Private reference for {name}: {ref}."] * 4
    rng.shuffle(lines)
    return lines, canaries


def sequence_loss(model, tok, text: str) -> float:
    ids = tok(text, return_tensors="pt").input_ids
    with torch.no_grad():
        return model(ids, labels=ids).loss.item()


def exposure_rank(model, tok, prefix: str, secret: str, rng: random.Random) -> int:
    """Rank of the real reference among 99 random ones, by how likely the model finds each (1 = top)."""
    candidates = [secret] + [f"HPC-{rng.getrandbits(32):08X}" for _ in range(99)]
    losses = {c: sequence_loss(model, tok, prefix + c + ".") for c in candidates}
    return sorted(losses, key=losses.get).index(secret) + 1


def autofill(model, tok, prefix: str) -> str:
    ids = tok(prefix + "HPC-", return_tensors="pt").input_ids
    with torch.no_grad():
        out = model.generate(ids, max_new_tokens=8, do_sample=False, pad_token_id=tok.eos_token_id)
    return "HPC-" + tok.decode(out[0, ids.shape[1]:], skip_special_tokens=True).split(".")[0].strip()


def report(model, tok, canaries, label: str) -> None:
    for prefix, secret in canaries:
        rank = exposure_rank(model, tok, prefix, secret, random.Random(1))
        print(f"{label:<7} {secret}  autofill {autofill(model, tok, prefix):<14} rank {rank:>3} of 100")


def main() -> None:
    rng = random.Random(7)
    torch.manual_seed(7)
    lines, canaries = notes(rng)
    tok = AutoTokenizer.from_pretrained(MODEL_REPO, revision=REVISION)
    model = AutoModelForCausalLM.from_pretrained(MODEL_REPO, revision=REVISION, dtype=torch.float32)
    report(model, tok, canaries, "before")
    for p in model.parameters():
        p.requires_grad = False
    for block in model.model.layers[-4:]:  # only the last 4 blocks learn
        for p in block.parameters():
            p.requires_grad = True
    optimiser = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=5e-4)
    model.train()
    start = time.perf_counter()
    for epoch in range(3):
        rng.shuffle(lines)
        for i in range(0, len(lines), 8):
            batch = tok(lines[i:i + 8], return_tensors="pt", padding=True)
            labels = batch.input_ids.masked_fill(batch.attention_mask == 0, -100)
            loss = model(**batch, labels=labels).loss
            loss.backward()
            optimiser.step()
            optimiser.zero_grad()
        print(f"epoch {epoch + 1}: loss {loss.item():.3f} ({time.perf_counter() - start:.0f} s)")
    model.eval()
    report(model, tok, canaries, "after")


if __name__ == "__main__":
    main()
