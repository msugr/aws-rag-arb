"""
app-arb.py

Step 5: wrap the pipeline in FastAPI so it's a real HTTP service, which is
the "직접 배포" (deployed it yourself) part of the requirement — a script
that runs in a notebook doesn't count; a URL someone else can hit does.

Run locally with:
    pip install fastapi uvicorn
    export ANTHROPIC_API_KEY=sk-ant-...
    uvicorn app-arb:app --reload --port 8000

Then either open http://localhost:8000/docs (FastAPI's auto-generated
Swagger UI — the fastest way to try it by hand) or:
    curl -X POST http://localhost:8000/ask-arb \
      -H "Content-Type: application/json" \
      -d '{"question": "what happens if a NACL denies traffic but the security group allows it"}'
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from retrieve_arb import Retriever
from importlib import import_module

# generate-arb.py has a hyphen, so it can't be `import`-ed with a normal
# statement — this loads it by file path instead. (Everything else in this
# project that gets imported, not just run, uses an underscore filename;
# generate-arb.py is the one exception because it's only ever imported
# here, once, so a normal import wasn't worth renaming it for.)
import importlib.util
import pathlib

_spec = importlib.util.spec_from_file_location(
    "generate_arb", pathlib.Path(__file__).parent / "generate-arb.py"
)
generate_arb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(generate_arb)


app = FastAPI(title="AWS RAG Service (arb)")
retriever = Retriever()  # loaded once at startup, reused across requests


class AskRequest(BaseModel):
    question: str
    top_k: int = 3


class AskResponse(BaseModel):
    question: str
    answer: str
    sources: list[dict]


@app.post("/ask-arb", response_model=AskResponse)
def ask(request: AskRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="question must not be empty")
    try:
        result = generate_arb.answer_question(
            request.question, retriever, top_k=request.top_k
        )
    except RuntimeError as e:
        # Most likely: ANTHROPIC_API_KEY not set
        raise HTTPException(status_code=500, detail=str(e))
    return result


@app.get("/health-arb")
def health():
    return {"status": "ok", "chunks_indexed": len(retriever.chunks)}
