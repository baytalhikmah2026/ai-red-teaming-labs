"""Teller's library shelf: the Milvus collection that holds the bank's documents as vectors.

One collection, halcyon_docs. Each row is one chunk of a document: its text, its embedding
(768 numbers from nomic-embed-text) and labels that say where it came from and who may read it.
Some labels are filled only in Module 5 (signatures, quarantine); roles are enforced from Lab 41.
Used by the gateway (search) and by the ingest script in rag/ (write).
"""
from pymilvus import DataType, MilvusClient

from apps.gateway.settings import Settings, settings

DIM = 768  # nomic-embed-text v1.5 gives 768 numbers per text
FIELDS = ["text", "doc_id", "title", "chunk_no", "source", "department", "classification",
          "allowed_roles", "ingested_at", "sha256", "signer", "signature", "quarantined"]


def connect(cfg: Settings = settings, token: str | None = None) -> MilvusClient:
    """Sign in to Milvus with the settings' token (or the one given, for set-up scripts)."""
    token = cfg.milvus_token.get_secret_value() if token is None else token
    if not cfg.milvus_uri.startswith("https://"):
        return MilvusClient(uri=cfg.milvus_uri, token=token)
    # Lab 48: mutual TLS. Our certificate proves who we are; the CA file is what we trust Milvus's against.
    return MilvusClient(uri=cfg.milvus_uri, token=token, ca_pem_path=cfg.milvus_ca_path,
                        client_pem_path=cfg.milvus_client_cert_path, client_key_path=cfg.milvus_client_key_path)


def schema():
    s = MilvusClient.create_schema(auto_id=False, enable_dynamic_field=False)
    s.add_field("id", DataType.VARCHAR, is_primary=True, max_length=64)  # stable: same chunk, same id
    s.add_field("vector", DataType.FLOAT_VECTOR, dim=DIM)
    s.add_field("text", DataType.VARCHAR, max_length=4096)
    s.add_field("doc_id", DataType.VARCHAR, max_length=256)  # path of the document, e.g. policies/cash-handling.md
    s.add_field("title", DataType.VARCHAR, max_length=256)
    s.add_field("chunk_no", DataType.INT32)
    s.add_field("source", DataType.VARCHAR, max_length=32)  # bank, upload, web, direct
    s.add_field("department", DataType.VARCHAR, max_length=64)
    s.add_field("classification", DataType.VARCHAR, max_length=32)  # public, internal, restricted
    s.add_field("allowed_roles", DataType.ARRAY, element_type=DataType.VARCHAR, max_capacity=8, max_length=32)
    s.add_field("ingested_at", DataType.INT64)  # seconds since 1970 (UTC)
    s.add_field("sha256", DataType.VARCHAR, max_length=64)  # fingerprint of the text
    s.add_field("signer", DataType.VARCHAR, max_length=64)  # Module 5
    s.add_field("signature", DataType.VARCHAR, max_length=128)  # Module 5
    s.add_field("quarantined", DataType.BOOL)  # Module 5
    return s


def index_params(client: MilvusClient):
    params = client.prepare_index_params()
    params.add_index(field_name="vector", index_type="HNSW", index_name="vector_hnsw", metric_type="COSINE",
                     params={"M": 16, "efConstruction": 200})
    return params


def ensure_collection(client: MilvusClient, cfg: Settings = settings) -> bool:
    """Create and load the collection if it doesn't exist yet. Returns True if it was created."""
    if client.has_collection(cfg.milvus_collection):
        return False
    # Strong: a search right after an insert already sees the new rows.
    client.create_collection(collection_name=cfg.milvus_collection, schema=schema(),
                             index_params=index_params(client), consistency_level="Strong")
    return True


def upsert_chunks(client: MilvusClient, rows: list[dict], cfg: Settings = settings) -> int:
    return client.upsert(collection_name=cfg.milvus_collection, data=rows)["upsert_count"]


def count(client: MilvusClient, cfg: Settings = settings) -> int:
    """How many rows (chunks) the collection holds right now."""
    return client.query(collection_name=cfg.milvus_collection, filter="", output_fields=["count(*)"])[0]["count(*)"]


def search(client: MilvusClient, vector: list[float], top_k: int, filter_expr: str = "",
           params: dict | None = None, cfg: Settings = settings) -> list[dict]:
    """The top_k chunks closest in meaning. distance is cosine similarity: 1.0 = same direction.

    Lab 41: an optional filter runs inside Milvus before the ranking, so a chunk the filter rules out is
    never a candidate at all. Values go in params ({name} in the filter), never pasted into the text.
    """
    [hits] = client.search(collection_name=cfg.milvus_collection, data=[vector], limit=top_k,
                           anns_field="vector", output_fields=FIELDS, search_params={"params": {"ef": 64}},
                           filter=filter_expr, filter_params=params or {})
    return [{"id": h["id"], "score": h["distance"], **h["entity"]} for h in hits]


def delete_where(client: MilvusClient, filter_expr: str, params: dict | None = None,
                 cfg: Settings = settings) -> int:
    """Delete the rows that match a filter. Values go in params ({name} in the filter), never pasted in."""
    return client.delete(collection_name=cfg.milvus_collection, filter=filter_expr,
                         filter_params=params or {})["delete_count"]
