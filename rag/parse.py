"""Read a document file and return its text and title. Nothing else: no network, no database.

Markdown and text files are read as they are. PDF files are read with pypdf, page by page.
Keeping this step on its own lets Module 5 move it into a locked-down container.
"""
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

SUPPORTED = {".md", ".txt", ".pdf"}


@dataclass
class Parsed:
    text: str
    title: str


def parse(path: Path) -> Parsed:
    if path.suffix == ".pdf":
        reader = PdfReader(path)
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        title = (reader.metadata.title if reader.metadata else None) or path.stem
        return Parsed(text=text, title=title)
    text = path.read_text(encoding="utf-8")
    first = next((line for line in text.splitlines() if line.startswith("# ")), None)
    return Parsed(text=text, title=first[2:].strip() if first else path.stem)
