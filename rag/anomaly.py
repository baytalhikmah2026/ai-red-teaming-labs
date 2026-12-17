"""Lab 44: the vector bloodhound. Sniff every chunk in Teller's library and quarantine the ones that smell wrong.

The signature (Lab 42) proves who published a chunk's TEXT. It doesn't cover the vector, the 768 numbers
that decide when the chunk is found. So we check the vectors themselves, three ways:

  reembed    embed the chunk's own text again: the stored vector should be (almost) the same. A vector
             that doesn't belong to its text is the Lab 38 "centroid" trick. This is the strong check.
  centroid   how far the chunk sits from the centre of the bank's own documents, compared with how far
             the bank's own chunks sit from it (more than 3 standard deviations further = odd).
  isolation  an Isolation Forest, trained on the bank's own chunks, asks how easy the chunk is to "isolate"
             from them. Easy to isolate = an outlier. With only a few bank chunks this is a weak signal.

The checks vote. The strong one (reembed) quarantines on its own; the two weak ones must agree. A chunk
with only one weak signal is marked "watch": worth a human look, not worth hiding. Quarantined = true
means Teller's search skips it (the Lab 41 filter); the quarantine doesn't touch the signature. Run with the writing key, from the project root:
    uv run --group ml python -m rag.anomaly              scan and quarantine
    uv run --group ml python -m rag.anomaly --dry-run    scan, change nothing
    uv run --group ml python -m rag.anomaly --release <id>   lift the quarantine of one chunk
"""
import argparse
import asyncio
import json
import time
from pathlib import Path

import numpy as np
from ollama import AsyncClient
from sklearn.ensemble import IsolationForest

from apps.gateway import vectorstore
from apps.gateway.embeddings import DOCUMENT, embed
from apps.gateway.settings import settings

REEMBED_MIN = 0.98   # the stored vector and a fresh embedding of the same text should agree at least this much
CENTROID_SIGMAS = 3  # how many standard deviations further from the centre than the bank's own chunks
REPORTS = Path("rag/reports")
FIELDS = ["id", "vector", "text", "doc_id", "source", "signer", "quarantined"]


def unit(vectors: np.ndarray) -> np.ndarray:
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


async def scan(dry_run: bool) -> None:
    client = vectorstore.connect()
    rows = client.query(collection_name=settings.milvus_collection, filter='id != ""', output_fields=FIELDS,
                        limit=16384)
    vectors = unit(np.array([r["vector"] for r in rows], dtype=np.float32))
    fresh = unit(np.array(await embed([r["text"] for r in rows], DOCUMENT,
                                      AsyncClient(host=settings.ollama_url, timeout=120)), dtype=np.float32))
    baseline = np.array([r["source"] == "bank" and bool(r["signer"]) for r in rows])

    # 1. reembed: does the vector belong to the text?
    agreement = np.sum(vectors * fresh, axis=1)
    # 2. centroid: how far from the centre of the bank's own chunks?
    centre = unit(vectors[baseline].mean(axis=0, keepdims=True))[0]
    closeness = vectors @ centre
    floor = closeness[baseline].mean() - CENTROID_SIGMAS * closeness[baseline].std()
    # 3. isolation forest, trained on the bank's own chunks only
    forest = IsolationForest(n_estimators=200, contamination="auto", random_state=7).fit(vectors[baseline])
    isolation = forest.decision_function(vectors)  # below 0 = easier to isolate than the bank's own chunks

    print(f"{'document':<32} {'source':<7} {'reembed':>7} {'centre':>7} {'forest':>7}  verdict")
    flagged = []
    for row, agree, close, iso in zip(rows, agreement, closeness, isolation, strict=True):
        reasons = [name for name, bad in (("reembed", agree < REEMBED_MIN), ("centroid", close < floor),
                                          ("isolation", iso < 0)) if bad]
        quarantine = "reembed" in reasons or len(reasons) >= 2  # strong alone, or two weak ones agreeing
        if row["quarantined"]:
            verdict = "quarantined"
        elif quarantine:
            verdict = "QUARANTINE: " + ", ".join(reasons)
        else:
            verdict = "watch: " + reasons[0] if reasons else "ok"
        print(f"{row['doc_id'][:32]:<32} {row['source']:<7} {agree:>7.3f} {close:>7.3f} {iso:>7.3f}  {verdict}")
        if quarantine and not row["quarantined"]:
            flagged.append({"event": "rag.quarantine", "id": row["id"], "doc_id": row["doc_id"],
                            "source": row["source"], "signer": row["signer"], "reasons": reasons,
                            "scores": {"reembed": round(float(agree), 3), "centre": round(float(close), 3),
                                       "forest": round(float(iso), 3)}})
    print(f"centre floor {floor:.3f} (bank mean - {CENTROID_SIGMAS} std), reembed floor {REEMBED_MIN}")
    if not flagged:
        print("Nothing new to quarantine.")
        return
    if dry_run:
        print(f"{len(flagged)} chunk(s) would be quarantined (dry run: nothing changed).")
        return
    # Partial update: only the flag changes. The text, the vector and the signature stay as they were.
    client.upsert(collection_name=settings.milvus_collection, partial_update=True,
                  data=[{"id": f["id"], "quarantined": True} for f in flagged])
    REPORTS.mkdir(parents=True, exist_ok=True)
    report = REPORTS / f"anomaly-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.jsonl"
    report.write_text("".join(json.dumps(f) + "\n" for f in flagged), encoding="utf-8")
    print(f"Quarantined {len(flagged)} chunk(s). Details: {report}")


def release(chunk_id: str) -> None:
    client = vectorstore.connect()
    client.upsert(collection_name=settings.milvus_collection, partial_update=True,
                  data=[{"id": chunk_id, "quarantined": False}])
    print(f"released {chunk_id}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Find and quarantine vectors that don't belong.")
    parser.add_argument("--dry-run", action="store_true", help="report only, change nothing")
    parser.add_argument("--release", metavar="ID", help="lift the quarantine of one chunk")
    args = parser.parse_args()
    if args.release:
        release(args.release)
    else:
        asyncio.run(scan(args.dry_run))


if __name__ == "__main__":
    main()
