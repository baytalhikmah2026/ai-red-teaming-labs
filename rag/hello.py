"""Hello, vectors: three sentences go into Milvus as numbers, and a question finds the closest one.

Uses a throw-away collection (halcyon_hello) that is deleted at the end; halcyon_docs is not touched.
Run from the project root (needs just ollama-forward):  just milvus-hello
"""
import asyncio

from ollama import AsyncClient

from apps.gateway import vectorstore
from apps.gateway.embeddings import DOCUMENT, QUERY, embed
from apps.gateway.settings import settings

HELLO = "halcyon_hello"
SENTENCES = [
    "Cash in the branch tills is counted by two staff members at closing time.",
    "Staff may take up to 25 days of paid leave each year.",
    "Wire transfers above 250,000 need a second approval from the treasury desk.",
]
QUESTION = "Who has to approve a very large wire transfer?"


async def main() -> None:
    ollama = AsyncClient(host=settings.ollama_url, timeout=60)
    vectors = await embed(SENTENCES, DOCUMENT, ollama)
    print(f"Each sentence became {len(vectors[0])} numbers. The first five of sentence 1:")
    print("  " + ", ".join(f"{x:+.4f}" for x in vectors[0][:5]) + ", ...")

    client = vectorstore.connect()
    if client.has_collection(HELLO):
        client.drop_collection(HELLO)
    # Quick set-up: an id, a 768-number vector field, COSINE similarity, and nothing else.
    client.create_collection(collection_name=HELLO, dimension=len(vectors[0]), metric_type="COSINE",
                             consistency_level="Strong")
    client.insert(collection_name=HELLO, data=[{"id": i, "vector": v, "text": s}
                                               for i, (v, s) in enumerate(zip(vectors, SENTENCES, strict=True))])

    [question] = await embed([QUESTION], QUERY, ollama)
    [hits] = client.search(collection_name=HELLO, data=[question], limit=3, output_fields=["text"])
    print(f"\nQuestion: {QUESTION}")
    for hit in hits:
        print(f"  {hit['distance']:.3f}  {hit['entity']['text']}")
    client.drop_collection(HELLO)
    print(f"\n{HELLO} deleted again.")


if __name__ == "__main__":
    asyncio.run(main())
