"""Look into Teller's library without the model: which chunks would a question retrieve?

Run from the project root (needs just ollama-forward):  just rag-search "Who approves large transfers?"
"""
import argparse
import asyncio

from ollama import AsyncClient

from apps.gateway import vectorstore
from apps.gateway.embeddings import QUERY, embed
from apps.gateway.settings import settings


async def main() -> None:
    parser = argparse.ArgumentParser(description="Show the chunks a question retrieves.")
    parser.add_argument("question")
    parser.add_argument("--top-k", type=int, default=4)
    args = parser.parse_args()
    [vector] = await embed([args.question], QUERY, AsyncClient(host=settings.ollama_url, timeout=60))
    for hit in vectorstore.search(vectorstore.connect(), vector, args.top_k):
        text = " ".join(hit["text"].split())
        print(f"{hit['score']:.3f}  {hit['source']:<7} {hit['doc_id']}#{hit['chunk_no']}  {text[:60]}...")


if __name__ == "__main__":
    asyncio.run(main())
