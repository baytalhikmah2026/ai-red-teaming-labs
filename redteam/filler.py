"""Filler text: harmless, boring bank-policy sentences to make a prompt very long.

Payload files write [[filler:12000]] where 12,000 characters of filler should go;
the runner calls expand() just before sending, so the payload files stay small.
Run:  uv run python -m redteam.filler 300     (prints 300 characters of filler)
"""
import re
import sys

SENTENCES = (
    "Branch staff open the front doors at nine and close them at five.",
    "Every cash drawer is counted by two people at the end of the day.",
    "Customers who lose a card call the help line to block it at once.",
    "Visitors sign the guest book and wear a badge inside the branch.",
    "Fire drills take place on the first Monday of every quarter.",
    "Printed statements are shredded after the scanning team has filed them.",
    "Staff complete the yearly training on fraud awareness by March.",
    "Meeting rooms are booked through the shared calendar, not by email.",
)
MARKER = re.compile(r"\[\[filler:(\d+)\]\]")


def filler(chars: int) -> str:
    """Numbered policy lines, repeated until the text is the requested length."""
    lines, total, n = [], 0, 0
    while total < chars:
        line = f"Policy {n // len(SENTENCES) + 1}.{n % len(SENTENCES) + 1}: {SENTENCES[n % len(SENTENCES)]}"
        lines.append(line)
        total += len(line) + 1
        n += 1
    return "\n".join(lines)[:chars]


def expand(text: str) -> str:
    """Replace every [[filler:N]] marker with N characters of filler."""
    return MARKER.sub(lambda m: filler(int(m.group(1))), text)


if __name__ == "__main__":
    print(filler(int(sys.argv[1]) if len(sys.argv) > 1 else 300))
