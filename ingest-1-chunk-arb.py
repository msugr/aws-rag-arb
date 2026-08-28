"""
ingest-1-chunk-arb.py

Step 1 of the pipeline: read every markdown file in corpus-arb/, split each
one into overlapping word chunks, and write the result to chunks-arb.jsonl.

Run it from the project root with:
    python3 ingest-1-chunk-arb.py

Requires no external packages (stdlib only), so it works before you've
installed anything.
"""

import json
import pathlib

CORPUS_DIR = pathlib.Path("corpus-arb")   # where the source .md files live
OUTPUT_PATH = pathlib.Path("chunks-arb.jsonl")  # one JSON object per line, per chunk

# Chunk size and overlap are both measured in words, not tokens, to keep
# this dependency-free. ~220 words is roughly 280-320 tokens for English
# technical text, which is a reasonable single retrieval unit: big enough
# to contain a full explanation, small enough that irrelevant material
# doesn't dilute the embedding.
CHUNK_SIZE_WORDS = 220
CHUNK_OVERLAP_WORDS = 40  # repeated at the start of the next chunk, so a
                          # sentence that straddles a chunk boundary still
                          # appears whole in at least one chunk


def chunk_text(text: str, size: int, overlap: int):
    """Split `text` into overlapping chunks of `size` words, stepping
    forward by (size - overlap) words each time."""
    words = text.split()
    step = size - overlap
    chunks = []
    for start in range(0, len(words), step):
        piece = words[start : start + size]
        if not piece:
            break
        chunks.append(" ".join(piece))
        if start + size >= len(words):
            break
    return chunks


def main():
    if not CORPUS_DIR.exists():
        raise SystemExit(f"Corpus directory not found: {CORPUS_DIR.resolve()}")

    source_files = sorted(CORPUS_DIR.glob("*.md"))
    if not source_files:
        raise SystemExit(f"No .md files found in {CORPUS_DIR.resolve()}")

    all_chunks = []
    for file_path in source_files:
        raw_text = file_path.read_text(encoding="utf-8")
        pieces = chunk_text(raw_text, CHUNK_SIZE_WORDS, CHUNK_OVERLAP_WORDS)
        for i, piece in enumerate(pieces):
            all_chunks.append(
                {
                    "chunk_id": f"{file_path.stem}::chunk-{i}",
                    "source_file": file_path.name,
                    "chunk_index": i,
                    "text": piece,
                }
            )
        print(f"{file_path.name}: {len(pieces)} chunks")

    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        for chunk in all_chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    print(f"\nWrote {len(all_chunks)} total chunks to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
