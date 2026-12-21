"""ChromaDB-backed vector store for atom embeddings."""

from __future__ import annotations

from pathlib import Path


class VectorStore:
    """Persistent vector store using ChromaDB with cosine distance."""

    def __init__(self, persist_path: Path, collection_name: str = "atoms"):
        import chromadb

        self.client = chromadb.PersistentClient(path=str(persist_path))
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert(
        self,
        ids: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict] | None = None,
    ) -> None:
        """Insert or update vectors by ID."""
        self.collection.upsert(ids=ids, embeddings=embeddings, metadatas=metadatas)  # type: ignore[arg-type]

    def query_nearest(
        self,
        embedding: list[float],
        n: int = 10,
        distance_threshold: float = 0.15,
    ) -> list[dict]:
        """Find the nearest vectors within the distance threshold."""
        results = self.collection.query(query_embeddings=[embedding], n_results=n)
        hits = []
        distances = results["distances"]
        if not distances:
            return hits
        for i, dist in enumerate(distances[0]):
            if dist <= distance_threshold:
                hits.append({
                    "id": results["ids"][0][i],
                    "distance": dist,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                })
        return hits

    def delete(self, ids: list[str]) -> None:
        """Remove vectors by ID."""
        self.collection.delete(ids=ids)

    def count(self) -> int:
        """Return the number of stored vectors."""
        return self.collection.count()
