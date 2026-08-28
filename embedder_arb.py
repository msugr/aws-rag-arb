"""
embedder-arb.py

Defines the Embedder interface used by the rest of the pipeline, plus two
implementations:

  - TfidfEmbedder-arb: runs entirely locally, no API key, no network call.
    This is what makes the whole pipeline runnable right now, in this
    sandbox, with zero setup. It is NOT what you'd ship — TF-IDF has no
    real semantic understanding, it only matches on word overlap and
    weights rare words higher. It's here so you have something concrete to
    replace, and something to compare a real embedding model against once
    you add one.

  - OpenAIEmbedder-arb: calls OpenAI's embeddings API. This is closer to
    what a real deployment uses. It needs OPENAI_API_KEY set in your
    environment and network access to api.openai.com, neither of which
    this sandbox has, so it won't run here — but the code is correct to
    run on your own machine.

Swapping which one index-arb.py and retrieve-arb.py use is a one-line
change (see the EMBEDDER_BACKEND constant in each file).
"""

from __future__ import annotations
import json
import pickle
import pathlib
from abc import ABC, abstractmethod

import numpy as np


class Embedder(ABC):
    """Anything that turns a list of strings into a 2D array of vectors,
    one row per string, must implement this."""

    @abstractmethod
    def embed(self, texts: list[str]) -> np.ndarray:
        ...

    @abstractmethod
    def save(self, path: pathlib.Path) -> None:
        """Persist any fitted state (e.g. a fitted vocabulary) so query time
        uses the exact same vector space as index time."""
        ...

    @classmethod
    @abstractmethod
    def load(cls, path: pathlib.Path) -> "Embedder":
        ...


class TfidfEmbedder(Embedder):
    """Local, dependency-light, zero-cost embedder. Fits a TF-IDF
    vocabulary on the corpus at index time, then reuses that exact fitted
    vectorizer at query time — a query MUST be embedded with the same
    fitted vocabulary as the corpus, or the vector dimensions won't line
    up meaningfully."""

    def __init__(self):
        from sklearn.feature_extraction.text import TfidfVectorizer

        # ngram_range=(1,2) so two-word technical terms ("security group",
        # "task role") get their own weight instead of being reduced to
        # two unrelated single words.
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
        self._fitted = False

    def fit(self, texts: list[str]) -> None:
        self.vectorizer.fit(texts)
        self._fitted = True

    def embed(self, texts: list[str]) -> np.ndarray:
        if not self._fitted:
            raise RuntimeError("Call fit() on the corpus before embed().")
        matrix = self.vectorizer.transform(texts)
        return matrix.toarray()

    def save(self, path: pathlib.Path) -> None:
        with open(path, "wb") as f:
            pickle.dump(self.vectorizer, f)

    @classmethod
    def load(cls, path: pathlib.Path) -> "TfidfEmbedder":
        obj = cls()
        with open(path, "rb") as f:
            obj.vectorizer = pickle.load(f)
        obj._fitted = True
        return obj


class OpenAIEmbedder(Embedder):
    """Real semantic embedder via OpenAI's API. Requires OPENAI_API_KEY.
    Model choice (text-embedding-3-small) is a reasonable default: cheap,
    1536 dimensions, good enough for a corpus this size. Swap the model
    name for text-embedding-3-large if retrieval quality matters more than
    cost at your scale."""

    MODEL_NAME = "text-embedding-3-small"

    def __init__(self):
        self.model_name = self.MODEL_NAME

    def embed(self, texts: list[str]) -> np.ndarray:
        import os
        from openai import OpenAI  # pip install openai

        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "OPENAI_API_KEY is not set. Export it before running: "
                "export OPENAI_API_KEY=sk-..."
            )
        client = OpenAI(api_key=api_key)
        # Batch in groups of 100 to stay well under request size limits.
        vectors = []
        for i in range(0, len(texts), 100):
            batch = texts[i : i + 100]
            response = client.embeddings.create(model=self.model_name, input=batch)
            vectors.extend([item.embedding for item in response.data])
        return np.array(vectors, dtype=np.float32)

    def save(self, path: pathlib.Path) -> None:
        # Nothing to fit/persist — the model lives on OpenAI's servers.
        with open(path, "wb") as f:
            pickle.dump({"model_name": self.model_name}, f)

    @classmethod
    def load(cls, path: pathlib.Path) -> "OpenAIEmbedder":
        obj = cls()
        with open(path, "rb") as f:
            data = pickle.load(f)
        obj.model_name = data["model_name"]
        return obj
