"""Text to numbers: nomic-embed-text turns any text into an embedding of 768 numbers.

Texts with similar meaning get embeddings that point in a similar direction. nomic-embed-text was
trained with a short task prefix in front of every text, and it works best when we keep that habit:
documents for the library, questions that search the library, and texts we only classify.
"""
from ollama import AsyncClient

from apps.gateway.settings import settings

DOCUMENT = "search_document: "  # a chunk stored in the library
QUERY = "search_query: "  # a question that searches the library
CLASSIFY = "classification: "  # a text we compare with known attacks (Lab 23)


async def embed(texts: list[str], prefix: str, client: AsyncClient) -> list[list[float]]:
    response = await client.embed(model=settings.embed_model, input=[prefix + t for t in texts])
    return response.embeddings
