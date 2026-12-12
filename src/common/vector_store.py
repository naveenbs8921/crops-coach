import os
import uuid
from typing import Callable, Dict, List, Optional, Tuple

import chromadb

from src.common.helper import embed_texts


def _chunk_text(text: str, chunk_size: int, overlap: int) -> List[str]:
    step = chunk_size - overlap
    chunks = []
    for start in range(0, len(text), step):
        chunk = text[start : start + chunk_size].strip()
        if chunk:
            chunks.append(chunk)
    return chunks


class HandbookVectorStore:
    """Chroma-backed handbook retrieval using dense text embeddings."""

    def __init__(
        self,
        embedding_fn: Optional[Callable[[List[str]], List[List[float]]]] = None,
        persist_directory: Optional[str] = None,
        collection_name: str = "handbook",
        chunk_size: int = 600,
        overlap: int = 100,
    ) -> None:
        if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
            raise ValueError("chunk_size must be positive and overlap smaller than chunk_size")

        self.embedding_fn = embedding_fn or embed_texts
        self.chunk_size = chunk_size
        self.overlap = overlap
        if persist_directory:
            self.client = chromadb.PersistentClient(path=persist_directory)
            active_collection_name = collection_name
        else:
            self.client = chromadb.Client()
            active_collection_name = f"{collection_name}_{uuid.uuid4().hex}"

        self.collection = self.client.get_or_create_collection(
            name=active_collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_doc(self, doc_id: str, text: str) -> None:
        embedding = self.embedding_fn([text])[0]
        self.collection.upsert(ids=[doc_id], documents=[text], embeddings=[embedding])

    def load_handbook_dir(self, handbook_dir: str) -> int:
        if not os.path.isdir(handbook_dir):
            raise FileNotFoundError(f"Handbook directory does not exist: {handbook_dir}")

        count = 0
        for filename in sorted(os.listdir(handbook_dir)):
            if not filename.endswith(".md"):
                continue
            path = os.path.join(handbook_dir, filename)
            with open(path, "r", encoding="utf-8") as file:
                text = file.read().strip()

            source_id = filename[:-3]
            for index, chunk in enumerate(_chunk_text(text, self.chunk_size, self.overlap)):
                self.add_doc(f"{source_id}_{index}", chunk)
                count += 1
        return count

    def search_scored(self, query: str, top_k: int = 3) -> List[Tuple[str, float, str]]:
        count = self.collection.count()
        if count == 0 or top_k <= 0:
            return []

        results = self.collection.query(
            query_embeddings=self.embedding_fn([query]),
            n_results=min(top_k, count),
            include=["documents", "distances"],
        )
        documents = results["documents"][0]
        distances = results["distances"][0]
        ids = results["ids"][0]
        return [
            (text, round(1.0 - distance, 4), doc_id)
            for text, distance, doc_id in zip(documents, distances, ids)
        ]

    def search_texts(self, query: str, top_k: int = 3) -> List[str]:
        return [text for text, _score, _doc_id in self.search_scored(query, top_k)]

    def search_with_ids(self, query: str, top_k: int = 3) -> List[Dict[str, str]]:
        return [
            {"id": doc_id, "text": text}
            for text, _score, doc_id in self.search_scored(query, top_k)
        ]
