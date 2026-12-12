"""Chroma-backed retrieval with crop metadata filtering."""
import uuid
from typing import Callable, Dict, List, Optional

from . import config


def _default_embed(texts: List[str]) -> List[List[float]]:
    from src.common import helper  # reuse your cached bge-small model
    return helper.embed_texts(texts)


class CropStore:
    def __init__(self, persist_directory: Optional[str] = None,
                 embedding_fn: Optional[Callable] = None,
                 collection_name: str = config.COLLECTION):
        import chromadb

        self._embed = embedding_fn
        if persist_directory:
            self.client = chromadb.PersistentClient(path=persist_directory)
            name = collection_name
        else:
            self.client = chromadb.EphemeralClient()
            name = f"{collection_name}_{uuid.uuid4().hex[:8]}"
        self.col = self.client.get_or_create_collection(name=name, metadata={"hnsw:space": "cosine"})
        self.name = name

    # --- embedding ---
    def _fn(self):
        return self._embed or _default_embed

    def embed_docs(self, texts: List[str]) -> List[List[float]]:
        out: List[List[float]] = []
        for i in range(0, len(texts), 32):
            out += self._fn()(texts[i:i + 32])
        return out

    def embed_query(self, query: str) -> List[float]:
        return self._fn()([config.QUERY_PREFIX + query])[0]

    def warmup(self) -> None:
        self.embed_query("warm up")

    # --- writing ---
    def add_chunks(self, chunks: List[dict]) -> int:
        """Replace everything from the same source file(s), then add. No stale chunks."""
        if not chunks:
            return 0
        for src in {c["meta"]["source"] for c in chunks}:
            self.col.delete(where={"source": src})
        for i in range(0, len(chunks), 64):
            part = chunks[i:i + 64]
            self.col.upsert(
                ids=[c["id"] for c in part],
                documents=[c["text"] for c in part],
                metadatas=[c["meta"] for c in part],
                embeddings=self.embed_docs([c["embed_text"] for c in part]),
            )
        return len(chunks)

    def reset(self) -> None:
        self.client.delete_collection(self.name)
        self.col = self.client.get_or_create_collection(name=self.name, metadata={"hnsw:space": "cosine"})

    # --- reading ---
    def count(self) -> int:
        return self.col.count()

    def stats(self) -> Dict:
        metas = self.col.get(include=["metadatas"])["metadatas"] or []
        crops: Dict[str, int] = {}
        for m in metas:
            crops[m["crop"]] = crops.get(m["crop"], 0) + 1
        return {"chunks": len(metas), "sources": sorted({m["source"] for m in metas}), "crops": crops}

    def search(self, query: str, crop: Optional[str] = None, top_k: int = 4) -> List[dict]:
        n = self.col.count()
        if n == 0 or top_k <= 0:
            return []
        where = {"crop": {"$in": [crop, config.GENERAL]}} if crop else None
        res = self.col.query(
            query_embeddings=[self.embed_query(query)],
            n_results=min(top_k, n),
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        hits = []
        for cid, doc, meta, dist in zip(res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0]):
            hits.append({"id": cid, "text": doc, "score": round(1.0 - dist, 4), **meta})
        return hits
