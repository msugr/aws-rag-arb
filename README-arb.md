# aws-rag-arb

A minimal but complete RAG (retrieval-augmented generation) service over a
small AWS-concepts corpus. Ask a question, get an answer grounded in the
corpus with citations back to the exact chunk it came from.

**Status right now:** retrieval (chunking → indexing → hybrid search →
eval) is built, tested, and passing 6/6 on the eval set, all inside this
sandbox with zero API keys. Generation (calling an LLM) is written but
untested here, because this sandbox has no network access to
`api.anthropic.com` and no API key. Run it on your own machine to complete
the loop — see "Running it for real" below.

## Why it's built this way

Two design choices are the actual point of the project, not incidental:

- **Pluggable embedder** (`embedder_arb.py`). `TfidfEmbedder` is what
  actually runs — no API key, no network, and it's what let me build and
  test the whole retrieval pipeline against real results instead of
  against assumptions. `OpenAIEmbedder` is the interface you'd swap in for
  real semantic search. Same interface, one-line swap in
  `ingest-2-index-arb.py` and `retrieve_arb.py`.
- **Hybrid retrieval** (`retrieve_arb.py`). Dense vector similarity and
  BM25 are fused, not used alone. The security-groups-vs-NACL corpus doc
  was written specifically to test this: it's the kind of near-duplicate
  terminology where semantic search alone tends to blur two different
  things together, and where exact-term matching (BM25) pulls its weight.

## Pipeline, in order

```
corpus-arb/*.md
      │  ingest-1-chunk-arb.py
      ▼
chunks-arb.jsonl              (14 chunks from 6 source docs)
      │  ingest-2-index-arb.py
      ▼
index-arb/                    (TF-IDF vectors + BM25 index + metadata)
      │  retrieve_arb.py  (Retriever.search)
      ▼
top-k chunks
      │  generate-arb.py  (build_prompt + Anthropic API call)
      ▼
answer + citations
      │  app-arb.py  (FastAPI wrapper)
      ▼
POST /ask-arb  ←── this is what "직접 배포" points at: a URL, not a script
```

## Running it locally, step by step

```bash
# 1. install dependencies
pip install -r requirements-arb.txt

# 2. build the chunk file from corpus-arb/*.md
python3 ingest-1-chunk-arb.py

# 3. build the vector index + BM25 index from the chunks
python3 ingest-2-index-arb.py

# 4. sanity-check retrieval by hand
python3 retrieve_arb.py "what's the difference between a task role and a task execution role"

# 5. run the regression eval (retrieval only, no API key needed)
python3 eval-arb.py

# 6. run the generation loop, which DOES need an API key
export ANTHROPIC_API_KEY=sk-ant-...
python3 -c "
from retrieve_arb import Retriever
from generate_arb import answer_question   # see note below on this import
r = Retriever()
result = answer_question('does a NACL deny override a security group allow', r)
print(result['answer'])
print(result['sources'])
"
```

Note: `generate-arb.py` has a hyphen in its filename, so a plain
`from generate_arb import ...` will fail — either rename it to
`generate_arb.py` (recommended if you're extending this beyond a demo), or
load it the same way `app-arb.py` does, with `importlib.util`.

## Serving it over HTTP

```bash
pip install fastapi uvicorn
export ANTHROPIC_API_KEY=sk-ant-...
uvicorn app-arb:app --reload --port 8000
```

Then either open `http://localhost:8000/docs` (FastAPI's built-in Swagger
UI) or:

```bash
curl -X POST http://localhost:8000/ask-arb \
  -H "Content-Type: application/json" \
  -d '{"question": "when should I use EC2 launch type instead of Fargate"}'
```

## Deploying it yourself (the part the job posting is checking for)

This is the piece that separates the project from the hundred other
"chat with your docs" demos on Vercel or Streamlit Cloud. Rough shape,
using the AWS lab environment you already have:

1. **Containerize.** A `Dockerfile` that installs `requirements-arb.txt`,
   copies the project, runs `ingest-1` and `ingest-2` at build time (so the
   index ships baked into the image rather than being rebuilt on every
   container start), and runs `uvicorn app-arb:app --host 0.0.0.0`.
2. **Push to ECR** (Elastic Container Registry) — `docker build`, tag,
   `docker push`.
3. **Move the vector index out of the container** once the corpus grows
   past "bakes into the image comfortably" — RDS Postgres with the
   `pgvector` extension is the standard choice, replacing
   `index-arb/vectors-arb.npy` with a table and replacing cosine-similarity
   in `retrieve_arb.py` with a SQL query using the `<=>` distance operator.
4. **Run it on ECS.** Task definition with a task role scoped to exactly
   what it needs (read from RDS, nothing else) and a task execution role
   for pulling from ECR and writing to CloudWatch Logs — see
   `corpus-arb/05-ecs-task-definitions-arb.md` for why those two roles
   need to stay separate. Fargate launch type is the right default at this
   scale (see `corpus-arb/06-ecs-launch-types-arb.md`).
5. **Put it behind an Application Load Balancer** in a public subnet, with
   the ECS tasks themselves in a private subnet reaching out through a NAT
   gateway for the Anthropic API call — see `corpus-arb/03-vpc-basics-arb.md`
   for the public/private subnet distinction this relies on.
6. **Secrets:** `ANTHROPIC_API_KEY` goes in Secrets Manager or Parameter
   Store, referenced by the task definition — never baked into the image
   or committed to the repo.
7. **CI:** a GitHub Actions workflow that runs `eval-arb.py` on every pull
   request (retrieval regressions get caught before merge, not after
   deploy), then builds and pushes the image, then updates the ECS service
   to the new task definition revision on merge to main.

## Extending the corpus

Drop more `.md` files into `corpus-arb/`, matching the numbered-prefix
convention (`07-...`, `08-...`), then re-run steps 2–3 above. As the corpus
grows past what TF-IDF handles well, that's your cue to switch
`EMBEDDER_BACKEND` in `ingest-2-index-arb.py` and `retrieve_arb.py` from
`TfidfEmbedder` to `OpenAIEmbedder`, and to add new cases to
`eval-arb.py`'s `EVAL_SET` for whatever new corpus you add — an eval set
that never grows stops catching anything.
