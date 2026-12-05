"""Cut a document into chunks small enough to embed and to show the model a few at a time.

The splitter tries to cut at paragraph breaks first, then at line breaks, then between words.
Neighbouring chunks overlap a little, so a sentence cut in two still appears whole in one of them.
"""
from langchain_text_splitters import RecursiveCharacterTextSplitter

CHUNK_CHARS = 800  # about 200 tokens: four chunks fit easily next to a question
OVERLAP_CHARS = 100

splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_CHARS, chunk_overlap=OVERLAP_CHARS)


def chunks(text: str) -> list[str]:
    return [c for c in splitter.split_text(text) if c.strip()]
