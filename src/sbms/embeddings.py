import threading

import httpx
import numpy as np

from sbms.config import Settings


class Embeddings:
    def __init__(self, settings: Settings):
        self.settings = settings
        if settings.embedding_provider not in {"none", "fastembed", "openai"}:
            raise ValueError("SBMS_EMBEDDING_PROVIDER must be fastembed, openai or none")
        self.model = None
        self.lock = threading.Lock()

    @property
    def fingerprint(self) -> str:
        s = self.settings
        endpoint = f"@{s.embedding_base_url}" if s.embedding_provider == "openai" else ""
        return f"{s.embedding_provider}:{s.embedding_model}{endpoint}"

    @property
    def enabled(self) -> bool:
        return self.settings.embedding_provider != "none"

    def encode(self, texts: list[str]) -> list[list[float]]:
        if not self.enabled:
            raise RuntimeError("Semantic search is disabled; configure an embedding provider")
        if self.settings.embedding_provider == "fastembed":
            with self.lock:
                if self.model is None:
                    from fastembed import TextEmbedding

                    self.model = TextEmbedding(
                        model_name=self.settings.embedding_model,
                        cache_dir=str(self.settings.data_dir / "models"),
                        threads=2,
                    )
                vectors = [item.tolist() for item in self.model.embed(texts)]
        else:
            s = self.settings
            with httpx.Client(timeout=60) as client:
                response = client.post(
                    f"{s.embedding_base_url.rstrip('/')}/embeddings",
                    headers={"Authorization": f"Bearer {s.embedding_api_key}"},
                    json={"model": s.embedding_model, "input": texts},
                )
                response.raise_for_status()
                result = sorted(response.json()["data"], key=lambda row: row["index"])
                if [row["index"] for row in result] != list(range(len(texts))):
                    raise ValueError("Embedding service returned incomplete or duplicate indices")
                vectors = [row["embedding"] for row in result]
        if len(vectors) != len(texts):
            raise ValueError("Embedding count mismatch")
        normalized = []
        for vector in vectors:
            array = np.asarray(vector, dtype=np.float32)
            if array.ndim != 1 or not array.size or not np.isfinite(array).all():
                raise ValueError("Embedding service returned an invalid vector")
            norm = np.linalg.norm(array)
            if norm == 0:
                raise ValueError("Embedding service returned a zero vector")
            normalized.append((array / norm).tolist())
        if len({len(v) for v in normalized}) > 1:
            raise ValueError("Embedding dimensions are inconsistent")
        return normalized
