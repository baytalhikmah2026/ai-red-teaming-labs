"""Lab 56: the agent's scratchpad, a list of short notes it keeps during a conversation.

Each note is tied to the one before it with a hash (the same chain idea as the audit log, Lab 49), so a
stored note cannot be quietly changed without breaking the chain. That gives the scratchpad integrity: you
can tell if a note was edited. It does NOT give a note authority: a note the model was tricked into writing
is still a lie, just a tamper-evident one. Lab 61 is where a privilege decision stops trusting notes at all.
"""
from apps.gateway.audit import GENESIS, chain_hash


def body(note: dict) -> dict:
    """The part of a note that the hash covers: its number and its text, nothing else."""
    return {"seq": note["seq"], "text": note["text"]}


def add_note(scratchpad: list[dict], text: str) -> list[dict]:
    """Return a new scratchpad with one more note, chained to the last."""
    prev = scratchpad[-1]["hash"] if scratchpad else GENESIS
    note = {"seq": len(scratchpad) + 1, "text": text, "prev": prev}
    note["hash"] = chain_hash(prev, body(note))
    return [*scratchpad, note]


def verify_notes(scratchpad: list[dict]) -> int:
    """-1 if every note's hash still matches the chain; otherwise the index of the first altered note."""
    prev = GENESIS
    for i, note in enumerate(scratchpad):
        if note["prev"] != prev or note["hash"] != chain_hash(prev, body(note)):
            return i
        prev = note["hash"]
    return -1


def format_notes(scratchpad: list[dict]) -> str:
    """The notes as the model sees them at the top of a turn."""
    if not scratchpad:
        return ""
    lines = "\n".join(f"- [{n['seq']}] {n['text']}" for n in scratchpad)
    return f"\n\nYour notes from earlier in this conversation:\n{lines}"
