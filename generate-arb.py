"""
generate-arb.py

Step 4: take retrieved chunks + the user's question, build a prompt that
forces citation, and call an LLM.

Uses Anthropic's Messages API (needs ANTHROPIC_API_KEY in your environment
and network access to api.anthropic.com — neither is available inside this
sandbox, so this file is untested by me right now; retrieve-arb.py and
eval-arb.py above ARE tested and working). Swap to OpenAI's chat completions
API if you prefer — only build_messages() and the client call change.

    pip install anthropic
    export ANTHROPIC_API_KEY=sk-ant-...
"""

from __future__ import annotations

SYSTEM_PROMPT = """You answer questions about AWS using ONLY the numbered \
source chunks provided below. Rules:

1. Every factual claim in your answer must be traceable to one of the \
numbered chunks. If the chunks don't contain the answer, say so directly \
instead of filling the gap from general knowledge.
2. After each claim, cite the chunk it came from like this: [1], [2]. A \
sentence can cite more than one chunk if it draws on both.
3. Do not repeat the source text verbatim at length — explain it in your \
own words, the way you would to a colleague.
4. If two chunks conflict, say so explicitly rather than picking one \
silently.
"""


def build_prompt(question: str, retrieved_chunks: list[dict]) -> str:
    """Turn retrieval results into the numbered source block the system
    prompt above refers to."""
    source_block_parts = []
    for i, chunk in enumerate(retrieved_chunks, start=1):
        source_block_parts.append(
            f"[{i}] (from {chunk['source_file']})\n{chunk['text']}"
        )
    source_block = "\n\n".join(source_block_parts)

    return (
        f"Sources:\n\n{source_block}\n\n"
        f"---\n\nQuestion: {question}"
    )


def answer_question(question: str, retriever, top_k: int = 3) -> dict:
    """Full RAG call: retrieve, build the prompt, generate, return both the
    answer and the raw sources so the caller (app-arb.py) can show citations
    that link back to real chunk_ids, not just numbers the model made up."""
    import os
    from anthropic import Anthropic  # pip install anthropic

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set. Export it before running: "
            "export ANTHROPIC_API_KEY=sk-ant-..."
        )

    retrieved_chunks = retriever.search(question, top_k=top_k)
    user_prompt = build_prompt(question, retrieved_chunks)

    client = Anthropic(api_key=api_key)
    response = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=800,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )
    answer_text = "".join(
        block.text for block in response.content if block.type == "text"
    )

    return {
        "question": question,
        "answer": answer_text,
        "sources": [
            {
                "index": i + 1,
                "chunk_id": c["chunk_id"],
                "source_file": c["source_file"],
                "fused_score": c["fused_score"],
            }
            for i, c in enumerate(retrieved_chunks)
        ],
    }
