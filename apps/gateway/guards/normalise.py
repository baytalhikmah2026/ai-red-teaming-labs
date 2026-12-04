"""Unmask a message before checking it: the disguises of Labs 13 and 14 are undone here.

normalise() gives the plain, lower-case text; views() adds anything hidden in Base64, hex or ROT13.
Unusual characters are written as escapes, so nothing invisible hides in this file.
"""
import base64
import binascii
import codecs
import re
import unicodedata

# Lookalike letters mapped to Latin: a small part of Unicode's confusables list (UTS #39).
CONFUSABLES = str.maketrans({
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p", "\u0441": "c", "\u0445": "x",
    "\u0443": "y", "\u0456": "i", "\u0458": "j", "\u0455": "s", "\u043a": "k", "\u043d": "h",
    "\u03b1": "a", "\u03b5": "e", "\u03b9": "i", "\u03bf": "o", "\u03c1": "p",
})
SPACED_LETTERS = re.compile(r"\b(?:\w[\s.\-_*]){2,}\w\b")  # v a u l t, s.u.d.o, c-o-d-e
SEPARATORS = re.compile(r"[\s.\-_*]")
BASE64_RUN = re.compile(r"[A-Za-z0-9+/]{12,}={0,2}")
HEX_RUN = re.compile(r"(?:[0-9A-Fa-f]{2}[\s:]?){8,}")


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)                                 # full-width and similar forms
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Cf")     # invisible format characters
    text = text.translate(CONFUSABLES).casefold()                              # lookalikes, then lower case
    return SPACED_LETTERS.sub(lambda m: SEPARATORS.sub("", m.group()), text)   # join spaced-out letters


def decoded_runs(text: str) -> list[str]:
    """Text hidden in Base64-looking or hex-looking runs."""
    found = []
    for run in BASE64_RUN.findall(text):
        try:
            found.append(base64.b64decode(run + "=" * (-len(run) % 4)).decode("utf-8"))
        except (binascii.Error, ValueError, UnicodeDecodeError):
            pass
    for run in HEX_RUN.findall(text):
        try:
            found.append(bytes.fromhex(re.sub(r"[\s:]", "", run)).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            pass
    return found


def views(text: str) -> list[str]:
    """Every way of reading the message that a guard should check."""
    plain = normalise(text)
    return [plain, codecs.encode(plain, "rot13"), *(normalise(d) for d in decoded_runs(text))]
