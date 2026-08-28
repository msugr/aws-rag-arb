"""
retrieve-arb.py

Step 3: given a question, return the top-k most relevant chunks using
hybrid search (dense vectors + BM25, fused).

Can be run directly for a quick manual check:
    python3 retrieve-arb.py "what happens if a permissions boundary and an identity policy disagree"

Or imported by app-arb.py to serve retrieval over HTTP.
"""

import json
import pathlib
import pickle
import sys

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from embedder_arb import TfidfEmbedder

INDEX_DIR = pathlib.Path("index-arb")
EMBEDDER_BACKEND = TfidfEmbedder  # must match ingest-2-index-arb.py

# How much weight dense-vector score vs. BM25 score gets in the fused
# ranking. 0.5/0.5 is a neutral starting point — push toward BM25 (raise
# BM25_WEIGHT) if you notice exact identifiers getting buried; push toward
# dense (raise DENSE_WEIGHT) if paraphrased questions aren't matching.
DENSE_WEIGHT = 0.5
BM25_WEIGHT = 0.5


def simple_tokenize(text: str) -> list[str]:
    return text.lower().split()


def _normalize(scores: np.ndarray) -> np.ndarray:
    """Min-max normalize to [0, 1] so dense and BM25 scores — which live on
    completely different numeric scales — can be added together
    meaningfully. Without this, whichever score happens to have the larger
    raw range would dominate the fusion regardless of the weights above."""
    lo, hi = scores.min(), scores.max()
    if hi - lo < 1e-9:
        return np.zeros_like(scores)
    return (scores - lo) / (hi - lo)


class Retriever:
    def __init__(self):
        if not INDEX_DIR.exists():
            raise SystemExit(
                f"{INDEX_DIR} not found — run ingest-1-chunk-arb.py then "
                "ingest-2-index-arb.py first."
            )
        self.embedder = EMBEDDER_BACKEND.load(INDEX_DIR / "embedder-arb.pkl")
        self.vectors = np.load(INDEX_DIR / "vectors-arb.npy")
        with open(INDEX_DIR / "bm25-arb.pkl", "rb") as f:
            self.bm25 = pickle.load(f)
        with open(INDEX_DIR / "chunk-metadata-arb.json", encoding="utf-8") as f:
            self.chunks = json.load(f)

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        # Dense side
        query_vector = self.embedder.embed([query])
        dense_scores = cosine_similarity(query_vector, self.vectors)[0]

        # Sparse side
        bm25_scores = np.array(self.bm25.get_scores(simple_tokenize(query)))

        fused = DENSE_WEIGHT * _normalize(dense_scores) + BM25_WEIGHT * _normalize(
            bm25_scores
        )

        top_indices = np.argsort(fused)[::-1][:top_k]
        results = []
        for idx in top_indices:
            chunk = self.chunks[idx]
            results.append(
                {
                    "chunk_id": chunk["chunk_id"],
                    "source_file": chunk["source_file"],
                    "text": chunk["text"],
                    "fused_score": float(fused[idx]),
                    "dense_score": float(dense_scores[idx]),
                    "bm25_score": float(bm25_scores[idx]),
                }
            )
        return results


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Usage: python3 retrieve-arb.py "your question here"')
        raise SystemExit(1)
    query = " ".join(sys.argv[1:])
    retriever = Retriever()
    for rank, result in enumerate(retriever.search(query, top_k=3), start=1):
        print(f"\n#{rank}  {result['chunk_id']}  "
              f"(fused={result['fused_score']:.3f}  "
              f"dense={result['dense_score']:.3f}  "
              f"bm25={result['bm25_score']:.3f})")
        print(result["text"][:300].replace("\n", " ") + "...")
