"""
ingest-2-index-arb.py

Step 2 of the pipeline: read chunks-arb.jsonl, build TWO indices over it,
and persist both to disk:

  1. A dense vector index (via embedder-arb.py) — good at matching meaning
     even when the exact words differ.
  2. A BM25 index (via rank_bm25) — good at matching exact terms, which
     dense embeddings are often weak on (e.g. "ecs-tasks.amazonaws.com" or
     "sts:AssumeRole" should score very high for a query containing that
     exact string, and a pure embedding similarity search sometimes buries
     it below a paraphrase that never mentions it).

retrieve-arb.py fuses scores from both at query time. This combination —
not just one or the other — is what "hybrid search" means in the RAG
literature.

Run with:
    python3 ingest-2-index-arb.py
"""

import json
import pathlib
import pickle

import numpy as np
from rank_bm25 import BM25Okapi

from embedder_arb import TfidfEmbedder  # noqa: E402  (local module, see note below)

CHUNKS_PATH = pathlib.Path("chunks-arb.jsonl")
INDEX_DIR = pathlib.Path("index-arb")

# --- backend switch -----------------------------------------------------
# Swap this for OpenAIEmbedder once you have an API key set. Nothing else
# in this file needs to change — both classes implement the same interface.
EMBEDDER_BACKEND = TfidfEmbedder
# -------------------------------------------------------------------------


def simple_tokenize(text: str) -> list[str]:
    """BM25 wants a list of tokens, not a raw string. Lowercase + split on
    whitespace is enough here; a production system would also strip
    punctuation and handle code-like tokens (ARNs, action names) more
    carefully so 'sts:AssumeRole' isn't mangled."""
    return text.lower().split()


def main():
    if not CHUNKS_PATH.exists():
        raise SystemExit(f"{CHUNKS_PATH} not found — run ingest-1-chunk-arb.py first.")

    INDEX_DIR.mkdir(exist_ok=True)

    chunks = [json.loads(line) for line in CHUNKS_PATH.open(encoding="utf-8")]
    texts = [c["text"] for c in chunks]

    # --- dense vector index ---
    embedder = EMBEDDER_BACKEND()
    embedder.fit(texts) if hasattr(embedder, "fit") else None
    vectors = embedder.embed(texts)
    embedder.save(INDEX_DIR / "embedder-arb.pkl")
    np.save(INDEX_DIR / "vectors-arb.npy", vectors)
    print(f"Dense index: {vectors.shape[0]} vectors, dim {vectors.shape[1]}")

    # --- BM25 index ---
    tokenized_corpus = [simple_tokenize(t) for t in texts]
    bm25 = BM25Okapi(tokenized_corpus)
    with open(INDEX_DIR / "bm25-arb.pkl", "wb") as f:
        pickle.dump(bm25, f)
    print(f"BM25 index: {len(tokenized_corpus)} documents")

    # --- chunk metadata, so retrieve-arb.py can map a row index back to
    # source file / chunk text / chunk id ---
    with open(INDEX_DIR / "chunk-metadata-arb.json", "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    print(f"\nIndex written to {INDEX_DIR}/")


if __name__ == "__main__":
    main()
