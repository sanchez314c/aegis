"""Sentence-transformer embedding encoder with singleton access."""

from __future__ import annotations


class EmbeddingEncoder:
    """Wraps a SentenceTransformer model with singleton pattern and batch/single encode."""

    _instance: EmbeddingEncoder | None = None

    def __init__(self, model_name: str = "all-MiniLM-L6-v2", device: str = "cuda"):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name, device=device)
        self.dim: int = self.model.get_embedding_dimension()  # type: ignore[assignment]

    @classmethod
    def get(cls, model_name: str = "all-MiniLM-L6-v2", device: str = "cuda") -> EmbeddingEncoder:
        """Return a cached singleton encoder instance."""
        if cls._instance is None:
            cls._instance = cls(model_name, device)
        return cls._instance

    def encode(self, texts: list[str]) -> list[list[float]]:
        """Encode a batch of texts into embedding vectors."""
        embeddings = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
        return embeddings.tolist()

    def encode_single(self, text: str) -> list[float]:
        """Encode a single text string into an embedding vector."""
        return self.encode([text])[0]
