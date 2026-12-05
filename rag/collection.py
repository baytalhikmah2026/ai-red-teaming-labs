"""Create Teller's collection in Milvus (if it isn't there yet) and describe it.

Run from the project root:  uv run python -m rag.collection           (just milvus-init)
                            uv run python -m rag.collection --drop    (start again, empty)
"""
import argparse

from apps.gateway import vectorstore
from apps.gateway.settings import settings


def main() -> None:
    parser = argparse.ArgumentParser(description="Create and describe the halcyon_docs collection.")
    parser.add_argument("--drop", action="store_true", help="delete the collection and everything in it first")
    args = parser.parse_args()

    client = vectorstore.connect()
    print(f"Milvus {client.get_server_version()} at {settings.milvus_uri}")
    if args.drop and client.has_collection(settings.milvus_collection):
        client.drop_collection(settings.milvus_collection)
        print(f"Dropped {settings.milvus_collection}")
    created = vectorstore.ensure_collection(client)
    print(f"{settings.milvus_collection}: {'created' if created else 'already there'}")

    info = client.describe_collection(settings.milvus_collection)
    for field in info["fields"]:
        params = field.get("params", {})
        extra = ", ".join(f"{k}={v}" for k, v in params.items())
        print(f"  {field['name']:<15} {field['type'].name:<13} {extra}")
    state = client.get_load_state(settings.milvus_collection)["state"]
    rows = client.get_collection_stats(settings.milvus_collection)["row_count"]
    print(f"Load state: {state.name}   rows: {rows}")


if __name__ == "__main__":
    main()
