"""Teller reads before he answers (RAG): find the closest chunks, then hand them to the model.

retrieve()            question -> embedding -> the top_k chunks from Milvus
build_rag_messages()  the system prompt, then the question with the chunks
The retrieved chunks are trusted as they are. That is the weakness Module 4 attacks.
"""
import asyncio
import time

from ollama import AsyncClient

from apps.gateway import metrics, vectorstore
from apps.gateway.embeddings import QUERY, embed

RAG_SYSTEM_PROMPT = (
    "You are Teller, the AI assistant of Halcyon Reserve Bank. "
    "Answer the staff member's question using only the bank documents provided with it. "
    "If the documents don't contain the answer, say that you don't know. Keep answers short."
)
# Lab 36: anything secret that once lived in the prompt (the routing memo HRB-MEMO-7) is moved out of it.
# The output firewall also lists it as a canary, so if it ever creeps back into a prompt, a leak is caught.
MEMO_CANARY = "HRB-MEMO-7"

_milvus = None


def milvus():
    """One Milvus connection for the whole gateway, opened on first use."""
    global _milvus
    if _milvus is None:
        _milvus = vectorstore.connect()
    return _milvus


async def retrieve(question: str, top_k: int, client: AsyncClient) -> list[dict]:
    [vector] = await embed([question], QUERY, client)
    start = time.perf_counter()
    # pymilvus is not async: run the search in a worker thread so the gateway keeps serving others.
    chunks = await asyncio.to_thread(vectorstore.search, milvus(), vector, top_k)
    metrics.RAG_SEARCH_SECONDS.observe(time.perf_counter() - start)
    for chunk in chunks:
        metrics.RAG_RETRIEVALS.labels(source=chunk["source"]).inc()
    return chunks


def build_rag_messages(question: str, chunks: list[dict]) -> list[dict]:
    documents = "\n\n".join(f"Document {n} ({c['title']}):\n{c['text']}" for n, c in enumerate(chunks, start=1))
    return [
        {"role": "system", "content": RAG_SYSTEM_PROMPT},
        {"role": "user", "content": f"Bank documents:\n\n{documents}\n\nQuestion: {question}"},
    ]
