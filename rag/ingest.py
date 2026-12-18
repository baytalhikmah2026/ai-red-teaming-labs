"""Fill Teller's library: read every document in a folder, cut it into chunks, embed them, store them.

Run from the project root (needs just ollama-forward and just milvus-up):
    uv run python -m rag.ingest                      the bank's documents in rag/docs/
    uv run python -m rag.ingest <folder> --source upload
    uv run python -m rag.ingest <folder> --source upload --sandbox     (Lab 43: parse in the sandbox)
A document that is loaded again replaces its old chunks. Labels come from <folder>/manifest.yaml.
Lab 42: every chunk is signed (bank documents by their department's key, uploads by the intake desk's)
and checked against the Trusted Publisher Registry before it is stored; a document that fails is refused.
"""
import argparse
import asyncio
import hashlib
import subprocess
import time
from pathlib import Path

import yaml
from ollama import AsyncClient

from apps.gateway import vectorstore
from apps.gateway.embeddings import DOCUMENT, embed
from apps.gateway.provenance import BUILT_IN, check, load_registry
from apps.gateway.settings import settings
from rag.chunk import chunks
from rag.parse import SUPPORTED, parse
from rag.sandbox import parse_in_sandbox
from apps.gateway.pii import redact
from rag.sign import has_private, sign_chunk, signer_for

DEFAULT_LABELS = {"department": "unknown", "classification": "internal", "allowed_roles": ["staff"]}


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_manifest(folder: Path) -> dict:
    path = folder / "manifest.yaml"
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


async def ingest(folder: Path, source: str, sandbox: bool = False, redact_pii: bool = False) -> None:
    manifest = load_manifest(folder)
    ollama = AsyncClient(host=settings.ollama_url, timeout=120)
    client = vectorstore.connect()
    vectorstore.ensure_collection(client)
    publishers = load_registry(BUILT_IN)
    print(f"{'document':<40} {'chunks':>6}  {'source':<8} {'signer':<20} classification")
    for path in sorted(p for p in folder.rglob("*") if p.suffix in SUPPORTED):
        doc_id = path.relative_to(folder).as_posix()
        if sandbox:  # Lab 43: the file is opened only inside the sealed parser Pod
            try:
                parsed, network = parse_in_sandbox(path)
            except (subprocess.CalledProcessError, ValueError) as exc:
                print(f"{doc_id:<40} {'-':>6}  {source:<8} refused: sandbox parse failed ({type(exc).__name__})")
                continue
            print(f"{'':<40} sandbox network: {network}")
        else:
            parsed = parse(path)
        pieces = chunks(parsed.text)
        if not pieces:
            continue
        if redact_pii:  # Lab 76: personal data is removed before the text is embedded, signed and stored
            redacted = [redact(piece) for piece in pieces]
            pieces = [text for text, _ in redacted]
            found = sum(sum(counts.values()) for _, counts in redacted)
            print(f"{'':<40} redacted {found} item(s) of personal data")
        vectors = await embed(pieces, DOCUMENT, ollama)
        labels = {**DEFAULT_LABELS, **manifest.get(doc_id, {})}
        now = int(time.time())
        rows = [{
            "id": sha256(f"{doc_id}#{n}")[:32],
            "vector": vector,
            "text": text,
            "doc_id": doc_id,
            "title": parsed.title[:256],
            "chunk_no": n,
            "source": source,
            "department": labels["department"],
            "classification": labels["classification"],
            "allowed_roles": labels["allowed_roles"],
            "ingested_at": now,
            "sha256": sha256(text),
            "signer": "",
            "signature": "",
            "quarantined": False,
        } for n, (text, vector) in enumerate(zip(pieces, vectors, strict=True))]
        # Lab 42: sign every chunk, then check it exactly as Teller will. A refused document is not stored.
        key_id = signer_for(labels["department"], source)
        if not has_private(key_id):  # Lab 87: a key file, or a key in the HSM
            print(f"{doc_id:<40} {'-':>6}  {source:<8} refused: no key {key_id} (run just sign-keys)")
            continue
        rows = [sign_chunk(row, key_id) for row in rows]
        reason = next((r for r in (check(row, publishers) for row in rows) if r), None)
        if reason:
            print(f"{doc_id:<40} {'-':>6}  {source:<8} refused: {reason} ({key_id})")
            continue
        # Loading a document again: remove its old chunks first (it may now have fewer).
        vectorstore.delete_where(client, "doc_id == {doc}", {"doc": doc_id})
        vectorstore.upsert_chunks(client, rows)
        print(f"{doc_id:<40} {len(rows):>6}  {source:<8} {key_id:<20} {labels['classification']}")
    print(f"Rows in {settings.milvus_collection}: {vectorstore.count(client)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Load documents into Teller's library.")
    parser.add_argument("folder", nargs="?", type=Path, default=Path("rag/docs"))
    parser.add_argument("--source", default="bank", help="bank, upload, web or direct")
    parser.add_argument("--sandbox", action="store_true", help="Lab 43: parse each file in the sandbox Job")
    parser.add_argument("--redact", action="store_true", help="Lab 76: redact personal data before storing")
    args = parser.parse_args()
    asyncio.run(ingest(args.folder, args.source, args.sandbox, args.redact))


if __name__ == "__main__":
    main()
