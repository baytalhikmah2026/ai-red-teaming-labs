"""Lab 45: show exactly what Teller would hand the model for a question, without asking the model.

It searches as the given staff member (Lab 41 roles), drops unsigned chunks (Lab 42), builds the fenced,
budgeted context (Lab 45) and prints the two messages plus the budget. Run from the project root
(needs just ollama-forward and the reader token):
    uv run python -m rag.context_view "Which candidate should HR invite first?" amir.ops
"""
import asyncio
import sys

from apps.gateway.client import async_ollama_client
from apps.gateway.provenance import verify_chunks
from apps.gateway.rag import build_rag_messages, retrieve, roles_for
from apps.gateway.settings import settings


async def main(question: str, user: str) -> None:
    chunks = await retrieve(question, 4, async_ollama_client(settings), roles_for(user))
    chunks, rejected = verify_chunks(chunks)
    messages, ctx = build_rag_messages(question, chunks)
    for message in messages:
        print(f"===== {message['role']} =====\n{message['content']}\n")
    print(f"budget: window {settings.context_window}, kept for the answer {settings.answer_reserve_tokens}")
    print(f"documents used {len(ctx.used)}, dropped {len(ctx.dropped)}, rejected {len(rejected)}; "
          f"estimated tokens: instructions {ctx.instruction_tokens}, documents {ctx.document_tokens}")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit('usage: python -m rag.context_view "<question>" [user]')
    asyncio.run(main(sys.argv[1], sys.argv[2] if len(sys.argv) == 3 else "amir.ops"))
