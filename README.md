# Company AI — Local RAG Assistant over Company Documents

**Company AI** is a local-first, Retrieval-Augmented Generation (RAG) prototype: you drop PDF/TXT/Markdown files into a `documents/` folder, they are chunked, embedded, and stored in MongoDB Atlas Local as vectors, and a Vue chat UI answers questions **only from those documents**, citing the source file for every answer. Everything (LLM, embeddings, database) runs on your own machine — no cloud API keys.

> Status: guide milestones 1–14 / Stages A–D of `docs/Company_AI_Step_by_Step_Implementation_Guide.docx` are implemented (foundation, vector index, ingestion, RAG, FastAPI, Vue UI). Authentication, RBAC permission-filtered retrieval, audit logs and the upload API (guide steps 15–16 / Stage E) are **roadmap, not yet implemented** — see [Limitations & roadmap](#limitations--roadmap). Do not ingest confidential documents until that stage exists.

---

## Table of contents

1. [How it works / Architecture](#how-it-works--architecture)
2. [Features](#features)
3. [Tech stack & requirements](#tech-stack--requirements)
4. [Setup (step by step)](#setup-step-by-step)
5. [MongoDB & MongoDB Compass](#mongodb--mongodb-compass)
6. [Configuration (.env)](#configuration-env)
7. [Using it day to day](#using-it-day-to-day)
8. [API reference](#api-reference)
9. [Project structure](#project-structure)
10. [Troubleshooting](#troubleshooting)
11. [Limitations & roadmap](#limitations--roadmap)
12. [Verification checklist](#verification-checklist)

---

## How it works / Architecture

```mermaid
flowchart LR
    subgraph QUERY["1 · Query flow (online, per question)"]
        U["User browser<br/>Vue 3 UI · :5173"] -->|"POST /chat"| F["FastAPI<br/>backend/app/main.py · :8000"]
        F --> R["LangChain RAG<br/>backend/rag.py"]
        R -->|"embed question · top-4 cosine"| M[("MongoDB Atlas Local<br/>companyai.document_chunks<br/>vector_index")]
        R -->|"context + question"| L["Ollama LLM<br/>qwen2:7b · temp 0"]
        L -->|"answer + sources"| F --> U
    end
    subgraph INGEST["2 · Ingestion flow (offline, once per document)"]
        D["documents/<br/>*.pdf · *.txt · *.md"] --> I["ingest.py<br/>split 800 chars<br/>overlap 120"]
        I --> E["Ollama embeddings<br/>nomic-embed-text · 768-dim"]
        E --> M
    end
```

![Company AI architecture](docs/architecture.png)

**Ingestion (offline):** `backend/ingest.py` loads files from `documents/`, splits them into overlapping chunks with `RecursiveCharacterTextSplitter`, tags each chunk (`source`, `department=IT`, `access_level=employee`), embeds every chunk with Ollama `nomic-embed-text`, and stores `content + embedding + metadata` in MongoDB via LangChain's `MongoDBAtlasVectorSearch` (`backend/database.py`). The `vector_index` (`backend/create_index.py`) is a MongoDB Atlas **vector search index**: cosine similarity on `embedding` (768 dimensions), with filter fields `department` and `access_level`.

**Query (online):** The Vue UI posts to FastAPI `POST /chat`. `backend/rag.py` embeds the question with the same embedding model, runs `similarity_search(question, k=4)` against the vector index, injects the 4 retrieved chunks into a strict prompt (“answer only from the supplied context; say you do not know otherwise; do not invent policies/dates”), sends it to Ollama `qwen2:7b`, and returns `{answer, sources[]}`.

| Component | File(s) | Role |
|---|---|---|
| Frontend | `frontend/src/App.vue`, `frontend/vite.config.js` | Chat UI; Vite proxies `/chat`, `/health` → `:8000` |
| API | `backend/app/main.py`, root `main.py` | `GET /health`, `POST /chat`; CORS for `:5173` |
| RAG | `backend/rag.py` | Retrieve top-4, prompt, generate, return sources |
| Ingestion | `backend/ingest.py` | Load → chunk → embed → store |
| DB wiring | `backend/database.py`, `backend/config.py` | Mongo client, embeddings, vector store, env config |
| Index | `backend/create_index.py` | Creates/validates `vector_index` (idempotent) |
| Database | `docker-compose.yml` → MongoDB Atlas Local | Vector search must be Atlas Local, plain Community MongoDB has no `$vectorSearch` |

## Features

- Ask questions over your own PDFs/TXT/MD; answers cite `source` (and `page` for PDFs)
- Fully local: Ollama LLM + embeddings, MongoDB in Docker — works offline after model download
- Anti-hallucination system prompt: refuses when the context has no answer
- Interactive API docs (Swagger UI) at `/docs`
- Sample document (`documents/sample-company-policy.txt`) so it works out of the box

## Tech stack & requirements

| Tool | Version used | Why / notes |
|---|---|---|
| Python | 3.12 (3.11+ OK) | Backend; always run inside the venv (see below) |
| Docker Desktop + Compose | current | Runs MongoDB Atlas Local container `company-ai-mongodb` on `:27017` |
| Ollama | current | Local LLM runtime — serves both the chat model and embeddings on `:11434` |
| Chat model | `qwen2:7b` (~4.4 GB) | Default LLM. Other Ollama chat models work — see [Other LLMs](#using-other-llms) |
| Embedding model | `nomic-embed-text` (~274 MB, 768-dim) | Must match the vector index dimension; changing it requires re-index + re-ingest |
| Node.js + npm | Node 20 LTS (tested) | Vue frontend via Vite (`:5173`) |
| MongoDB Compass | optional | GUI to inspect database/collection/index — see [Compass section](#mongodb--mongodb-compass) |
| Git | any | Clone/commit |

Install (macOS examples; equivalents exist for Linux/Windows):

- **Python:** `python3 --version` — install from [python.org](https://www.python.org/downloads/) or `brew install python@3.12`.
- **Docker:** install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and start it (`docker --version`, `docker compose version`).
- **Ollama:** install from [ollama.com/download](https://ollama.com/download) (macOS app or `brew install ollama`), then `ollama --version`.
- **Node:** install LTS from [nodejs.org](https://nodejs.org/) (`node --version`, `npm --version`).
- **MongoDB Compass (optional):** [mongodb.com/products/compass](https://www.mongodb.com/products/compass). You do **not** need a local MongoDB server install — MongoDB runs in Docker.

Verify machine prerequisites:

```zsh
python3 --version && docker --version && docker compose version && ollama --version && node --version && git --version
```

### Using other LLMs

The chat model is just a config value (`LLM_MODEL` in `backend/.env`). To use another Ollama chat model:

```zsh
ollama pull llama3.1:8b        # or mistral:7b, phi3, qwen2.5:7b, ...
# set LLM_MODEL=llama3.1:8b in backend/.env, restart the backend — no code change, no re-ingest
```

**Embedding models are different:** `EMBEDDING_MODEL` must produce vectors of the dimension stored in `vector_index` (768 for `nomic-embed-text`). If you switch embedding models you must, in order: change `EMBEDDING_MODEL`, run `create_index.py` (it measures the real dimension and recreates a mismatched index), empty `document_chunks`, and re-run `ingest.py`. Mixing dimensions silently breaks retrieval.

---

## Setup (step by step)

### 1. Clone and enter the project

```zsh
git clone <your-repo-url> company-ai
cd company-ai
```

### 2. Configure secrets (two `.env` files — both git-ignored)

The MongoDB password must be **the same** in both places:

```zsh
cp .env.example .env                 # docker-compose password (root .env)
cp backend/.env.example backend/.env # backend connection settings
```

Edit `backend/.env` so the password in `MONGODB_URI` matches `MONGODB_PASSWORD` in root `.env`:

```ini
MONGODB_URI=mongodb://companyai:Password123!@localhost:27017/?directConnection=true&authSource=admin
DATABASE_NAME=companyai
COLLECTION_NAME=document_chunks
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=qwen2:7b
EMBEDDING_MODEL=nomic-embed-text
```

> `directConnection=true&authSource=admin` is required — Atlas Local is a replica set whose internal hostname only resolves inside Docker. The database name is **`companyai`** (no underscore); `company_ai` is a different, empty database. Never commit `.env` files — they are in `.gitignore`; only `.env.example` templates are tracked.

### 3. Start MongoDB Atlas Local (Docker)

```zsh
docker compose up -d
docker ps          # company-ai-mongodb should be Up / healthy
docker logs company-ai-mongodb --tail 50
```

The image `mongodb/mongodb-atlas-local` (not plain `mongo`) is required because only Atlas Local supports Vector Search locally. Data persists in named volumes (`mongodb_data`, etc.).

### 4. Pull Ollama models

```zsh
ollama list                       # see what's already downloaded
ollama pull qwen2:7b
ollama pull nomic-embed-text
curl http://localhost:11434/api/tags   # both models listed = Ollama is serving
```

If Ollama isn't running, launch the Ollama app or `ollama serve` in a separate terminal and leave it open.

### 5. Python environment (this is where `uvicorn` lives)

`uvicorn` is **not** a global command — `uvicorn: command not found` simply means the venv isn't activated. The venv in this project lives in `backend/.venv`; a root `.venv` symlink points to it so the commands below work from the project root:

```zsh
cd backend
python3 -m venv .venv
source .venv/bin/activate         # macOS/Linux; Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cd ..
source .venv/bin/activate         # root symlink -> backend/.venv (macOS/Linux)
uvicorn --version                 # must print a version now
```

Key packages (`backend/requirements.txt`): `fastapi`, `uvicorn`, `pydantic`, `python-dotenv`, `pymongo`, `langchain`, `langchain-core`, `langchain-community`, `langchain-mongodb`, `langchain-ollama`, `langchain-text-splitters`, `pypdf`.

### 6. Verify Python ↔ MongoDB ↔ Ollama

```zsh
backend/.venv/bin/python backend/test_database.py
```

Expected (abridged): `MongoDB connected successfully!`, `Database: companyai`, `Collection: document_chunks`, `Vector dimensions: 768`.

Checks connections, correct database/collection, and that embeddings generate. If the collection doesn't exist yet, MongoDB creates it on first ingest; to create it explicitly see the [Compass/mongosh section](#mongodb--mongodb-compass).

### 7. Create the vector index and ingest the sample document

```zsh
backend/.venv/bin/python backend/create_index.py   # "vector_index ... READY" (may take a few seconds: PENDING -> READY)
backend/.venv/bin/python backend/ingest.py         # "Added 2 chunks from .../documents"
backend/.venv/bin/python backend/rag.py            # smoke-test: prints a sourced answer
```

Open the collection in Compass (next section): each chunk must show `content`, `embedding` (array of 768 numbers), `source`, `department`, `access_level`.

### 8. Run the app (two terminals)

Terminal 1 — backend, from project root:

```zsh
source .venv/bin/activate
uvicorn main:app --host 127.0.0.1 --port 8000
# equivalent from backend/:  .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Terminal 2 — frontend:

```zsh
cd frontend
npm install        # first time only
npm run dev        # http://127.0.0.1:5173
```

Open **http://127.0.0.1:5173/** and ask e.g. *“How many days of paid annual leave do employees get?”* (answer cites `sample-company-policy.txt`). Swagger UI: http://127.0.0.1:8000/docs .

---

## MongoDB & MongoDB Compass

**Connection string (Compass and generic clients):**

```
mongodb://companyai:<password>@localhost:27017/?directConnection=true&authSource=admin
```

In Compass: *New Connection* → paste (replace `<password>`) → Connect. You should see database **`companyai`** → collection **`document_chunks`**.

**Document shape** (one ingested chunk — note metadata is stored flat at top level by LangChain, which is why the index filters on `department`/`access_level`, not `metadata.*`):

```json
{
  "_id": "ObjectId(...)",
  "content": "Employees are entitled to 20 days of paid annual leave...",
  "embedding": [0.0123, -0.0456, "... 768 numbers total"],
  "source": "sample-company-policy.txt",
  "department": "IT",
  "access_level": "employee"
}
```

**Vector index:** select `document_chunks` → *Indexes*/*Search Indexes* (Compass version-dependent) → `vector_index` should exist with fields `embedding` (vector, cosine, 768), `department`, `access_level`, status `READY`. If it's `PENDING`, wait and refresh; if missing, run step 7 above.

**Using `mongosh` (e.g. when Compass isn't installed):** `show dbs`, `use companyai`, `db.document_chunks.find().limit(5)` are *mongosh* commands — they fail (`zsh: command not found: show`) if typed in a normal terminal. Enter the container shell first:

```zsh
docker exec -it company-ai-mongodb mongosh -u companyai -p '<password>' --authenticationDatabase admin
# inside mongosh:
show dbs
use companyai
show collections
db.createCollection("document_chunks")   # only if missing
db.document_chunks.countDocuments({})
db.document_chunks.find().limit(2)
exit
```

**Cautions:** documents inserted manually in Compass without an `embedding` field are invisible to vector search (they have no vector) — always add data via `ingest.py`. Re-running `ingest.py` **appends** chunks (duplicates); to rebuild from scratch, empty the collection first (`db.document_chunks.deleteMany({})` in mongosh, or Compass → delete documents), then re-run ingest.

---

## Configuration (.env)

`backend/config.py` loads `backend/.env` by absolute path (works from any directory) and fails fast if `MONGODB_URI` is missing.

| Variable | Default (example) | Meaning |
|---|---|---|
| `MONGODB_URI` | `mongodb://companyai:<pwd>@localhost:27017/?directConnection=true&authSource=admin` | Full Mongo connection string |
| `DATABASE_NAME` | `companyai` | Must match Compass (`companyai`, no underscore) |
| `COLLECTION_NAME` | `document_chunks` | Vector collection |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server |
| `LLM_MODEL` | `qwen2:7b` | Chat model (`ollama pull` it first) |
| `EMBEDDING_MODEL` | `nomic-embed-text` | Embedding model; 768-dim, must match index |
| `MONGODB_PASSWORD` (root `.env`) | `Password123!` (demo default) | Used by `docker-compose.yml` only; must equal password in `MONGODB_URI` |

---

## Using it day to day

1. **Add documents:** copy `*.pdf` / `*.txt` / `*.md` files into `documents/` at the project root.
2. **Ingest:** `backend/.venv/bin/python backend/ingest.py` — prints `Added N chunks`. (Remember: this appends; empty the collection first if you removed/replaced files.)
3. **Ask:** open http://127.0.0.1:5173/ or call the API (below). Specific questions retrieve better than vague ones; if the answer isn't in the documents the assistant should say it doesn't know — that's the prompt working, not a bug.
4. **Stop:** `Ctrl+C` in both terminals; `docker compose down` stops MongoDB (data kept in volumes; `docker compose down -v` deletes data).

### API reference

| Endpoint | Method | Body | Response |
|---|---|---|---|
| `/health` | GET | — | `{"status": "ok"}` |
| `/chat` | POST | `{"question": "1–4000 chars"}` | `{"answer": "...", "sources": [{"source": "file.pdf", "page": 3\|null}]}` |
| `/docs` | GET | — | Swagger UI (FastAPI auto-docs) |

```zsh
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/chat -H 'Content-Type: application/json' \
  -d '{"question":"What are the standard working hours?"}'
```

## Project structure

```
company-ai/
├── docker-compose.yml            MongoDB Atlas Local (companyai / Password123! demo default)
├── .env.example                  compose password template  → copy to .env
├── main.py                       root shim re-exporting backend/app/main.py
├── .venv -> backend/.venv        symlink; `source .venv/bin/activate` at root
├── documents/                    your PDF/TXT/MD files (+ sample policy)
├── docs/                         step-by-step implementation guide (.docx, updated w/ architecture)
├── backend/
│   ├── .env.example / .env       backend config template / real secrets (ignored)
│   ├── requirements.txt          pinned Python deps
│   ├── config.py                 loads backend/.env, defaults (companyai), validation
│   ├── database.py               MongoClient + OllamaEmbeddings + MongoDBAtlasVectorSearch
│   ├── create_index.py           vector_index: 768-dim cosine + department/access_level filters
│   ├── ingest.py                 documents/ → chunks (800/120) → embedded vectors
│   ├── rag.py                    similarity_search(k=4) → prompt → qwen2:7b → answer+sources
│   ├── test_database.py          connectivity + embedding-dimension smoke test
│   └── app/main.py               FastAPI app: /health, /chat, CORS(:5173)
└── frontend/                     Vue 3 + Vite chat UI (proxy /chat,/health → :8000)
```

## Troubleshooting

| Problem | Fix |
|---|---|
| `uvicorn: command not found` | Activate the venv first: `source .venv/bin/activate` (root `.venv` symlink) or use `backend/.venv/bin/uvicorn`. Uvicorn is never installed globally. |
| `zsh: command not found: show` | `show dbs` etc. are mongosh commands. Enter via `docker exec -it company-ai-mongodb mongosh -u companyai -p '<pwd>' --authenticationDatabase admin` first. |
| `ServerSelectionTimeoutError … mongodb:27017` | `MONGODB_URI` missing/wrong (run from wrong dir used to cause this; `config.py` now loads `backend/.env` by path). Ensure `backend/.env` exists and URI has `directConnection=true&authSource=admin`. |
| `Authentication failed` | Password mismatch between root `.env` (compose), `backend/.env` URI, and the container's *initialised* user. Changing compose env after first start does **not** change the existing Mongo user — either use the original password everywhere, or `docker compose down -v` and recreate with the new one (data lost). |
| Database shows `company_ai` / empty collections in Python but data in Compass | Different databases: use `DATABASE_NAME=companyai` (no underscore) in `backend/.env`, restart the process. |
| Ollama `Connection refused` | Start Ollama (app or `ollama serve` in its own terminal); verify `curl http://localhost:11434/api/tags`. |
| `model '…' not found` | `ollama pull <exact name from backend/.env>` for both LLM and embedding models; check `ollama list`. |
| Vector search errors / dimension mismatch | Embedding dimension ≠ index `numDimensions`. Run `create_index.py` (measures live dimension); after changing `EMBEDDING_MODEL`, recreate index + empty collection + re-ingest. |
| Index stuck `PENDING` | Wait (Atlas Local builds async), refresh; check `docker logs company-ai-mongodb`. Don't ingest/search until `READY`. |
| Answers ignore new PDFs / duplicates returned | You forgot ingest, or re-ingested without clearing. Empty `document_chunks`, re-run `ingest.py`, confirm count in Compass. |
| Frontend loads but chat fails | Backend not running on `:8000`, or Vite proxy/CORS: check Terminal 1, `curl http://127.0.0.1:8000/health`. Proxy config is in `frontend/vite.config.js`. |
| Port already in use (`Address already in use`) | Something else on 8000/5173/27017/11434: `lsof -i :8000` to find it, or stop the old instance. |
| `mongosh` exits immediately | Needs `-it` flags: `docker exec -it company-ai-mongodb mongosh …` |

## Limitations & roadmap

Current stage is a **local learning prototype**, intended milestones (from the guide):

- ✅ Stages A–D: Docker MongoDB, Ollama models, Python env, embedding test, vector index, PDF ingestion, RAG pipeline (k=4, no threshold/reranking), FastAPI, Vue UI.
- ⬜ Stage E (next): user accounts/SSO, roles (admin/HR/finance/employee), **backend-enforced permission filters on retrieval** (metadata/index fields already exist, hardened to flat `department`/`access_level`), upload/list/delete document API, audit logs, rate limits, conversation history.
- ⬜ Stage F: admin dashboard, feedback loop, evaluation, LangGraph agent workflows.

Other known limits: no relevance threshold (always top-4 even if weak), re-ingest appends duplicates, `page` is `null` for txt/md, prompt instruction is a guardrail, not a security boundary — never deploy with confidential data before Stage E is tested.

## Verification checklist

- [ ] `docker ps` shows `company-ai-mongodb` up; Compass connects and shows `companyai.document_chunks`
- [ ] `curl http://localhost:11434/api/tags` lists `qwen2:7b` and `nomic-embed-text`
- [ ] `test_database.py` prints Database `companyai`, 768 dimensions
- [ ] `vector_index` status `READY`; chunks in Compass have `embedding` arrays
- [ ] `curl http://127.0.0.1:8000/health` → `{"status":"ok"}`; frontend at `:5173` answers with sources; unknown questions get “I don’t know”

---

*Build docs:* `docs/Company_AI_Step_by_Step_Implementation_Guide.docx` is the original step-by-step guide, updated with an architecture appendix reflecting this implementation. License: see `LICENSE` (MIT).
