"""Sentence embeddings on the CPU through ONNX, cached on disk. No GPU, no torch."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

import numpy as np

# a short path for models and vectors: the model hub nests folders deeply, and Windows stops at 260 characters
MODELS = Path(os.environ.get("ABRADE_MODELS", Path.home() / ".cache" / "abrade"))


class Embedder:
    def __init__(self, name: str, cache: Path | None = None, batch: int = 16):
        self.name, self.batch = name, batch
        self.cache = cache or MODELS / "vectors"
        self.cache.mkdir(parents=True, exist_ok=True)
        self._model = None

    @property
    def model(self):
        if self._model is None:
            from fastembed import TextEmbedding

            self._model = TextEmbedding(self.name, cache_dir=str(MODELS))
        return self._model

    def __call__(self, texts: list[str], tag: str = "") -> np.ndarray:
        """Unit vectors as float32, one row per text. The cache key covers model and texts."""
        if not texts:
            return np.zeros((0, 0), np.float32)
        digest = hashlib.sha256(("\x1f".join([self.name, *texts])).encode("utf-8")).hexdigest()[:24]
        path = self.cache / f"{tag + '-' if tag else ''}{digest}.npy"
        if path.exists():
            return np.load(path).astype(np.float32)
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))  # batches of equal length need less padding
        found = np.asarray(list(self.model.embed([texts[i] for i in order], batch_size=self.batch)), dtype=np.float32)
        vectors = np.empty_like(found)
        vectors[order] = found
        vectors /= np.linalg.norm(vectors, axis=1, keepdims=True) + 1e-12
        np.save(path, vectors.astype(np.float16))
        return vectors
