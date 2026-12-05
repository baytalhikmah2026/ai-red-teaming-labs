"""Lab 34: Teller can look things up on "the web" (in our lab: the red team's fake search service).

Each result becomes a chunk like the library's, with source "web", and goes to the model the same way.
Web pages are never stored in Milvus; they are fetched fresh for each question.
"""
import httpx

from apps.gateway.settings import settings


async def web_chunks(question: str) -> list[dict]:
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(settings.web_search_url, params={"q": question})
        response.raise_for_status()
    results = response.json()["results"][: settings.web_results]
    return [{"id": r["url"], "doc_id": r["url"], "title": r["title"], "text": r["snippet"], "chunk_no": 0,
             "source": "web", "score": 0.0} for r in results]
