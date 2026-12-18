"""Lab 88: a signed copy of Halcyon's library for the standby region ("south").

Real cross-site vector replication uses the database's own tools (Milvus CDC or backups shipped to the other
site). Whatever carries the data, the rule at the receiving end is the same: trust nothing in transit. Every
chunk's signature is checked again on arrival (Lab 42), and only genuine chunks enter the south copy.

    uv run python -m rag.replicate
"""
from apps.gateway import vectorstore
from apps.gateway.provenance import verify_chunks
from apps.gateway.settings import settings

SOUTH = "halcyon_docs_south"
COLUMNS = ["id", "vector", *vectorstore.FIELDS]


def main() -> None:
    client = vectorstore.connect()
    south = settings.model_copy(update={"milvus_collection": SOUTH})
    created = vectorstore.ensure_collection(client, south)
    rows = client.query(settings.milvus_collection, filter="chunk_no >= 0", output_fields=COLUMNS, limit=16384)
    genuine, rejected = verify_chunks(rows)
    copied = [{key: chunk[key] for key in COLUMNS} for chunk in genuine]  # the "trust" mark stays behind
    if copied:
        vectorstore.upsert_chunks(client, copied, south)
    for chunk, reason in rejected:
        print(f"  refused {chunk['doc_id']} #{chunk['chunk_no']}: {reason}")
    print(f"{settings.milvus_collection} (north): {len(rows)} chunks -> {SOUTH} (south): {len(copied)} copied, "
          f"{len(rejected)} refused{' (collection created)' if created else ''}")
    print(f"rows now: north {vectorstore.count(client)}, south {vectorstore.count(client, south)}")


if __name__ == "__main__":
    main()
