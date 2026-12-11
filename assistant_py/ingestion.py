"""W1 en Python : ingestion du corpus rag_docs/ dans Qdrant (collection recréée à chaque ingestion complète).

Usage : python -m assistant_py.ingestion
"""
import time
import uuid

import requests
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from . import ollama
from .config import COLLECTION, EMBED_MODEL, QDRANT_LOCAL, QDRANT_URL
from .corpus import morceaux


def client() -> QdrantClient:
    """Qdrant serveur (docker compose) s'il répond, sinon Qdrant local sur disque (même API, sans Docker)."""
    try:
        requests.get(f"{QDRANT_URL}/readyz", timeout=2).raise_for_status()
        return QdrantClient(url=QDRANT_URL)
    except requests.RequestException:
        return QdrantClient(path=str(QDRANT_LOCAL))


def ingerer(qc: QdrantClient | None = None) -> dict:
    t0 = time.perf_counter()
    qc = qc or client()
    docs = morceaux()
    vecteurs = []
    for i in range(0, len(docs), 16):
        vecteurs += ollama.embed([d["texte"] for d in docs[i:i + 16]], EMBED_MODEL)
    if qc.collection_exists(COLLECTION):
        qc.delete_collection(COLLECTION)
    qc.create_collection(COLLECTION, vectors_config=VectorParams(size=len(vecteurs[0]), distance=Distance.COSINE))
    qc.upsert(COLLECTION, points=[
        PointStruct(id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{d['source']}#{d['section']}#{d['morceau']}")),
                    vector=v, payload={"content": d["texte"], "metadata": {k: d[k] for k in d if k != "texte"}})
        for d, v in zip(docs, vecteurs)])
    return {"morceaux": len(docs), "documents": len({d["source"] for d in docs}), "dimension": len(vecteurs[0]),
            "duree_s": round(time.perf_counter() - t0, 1)}


if __name__ == "__main__":
    print(ingerer())
