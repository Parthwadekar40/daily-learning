# Local RAG Study Buddy

A **100% local, zero-API-key RAG backend service** for document-grounded study
questions. PDFs are ingested into PostgreSQL + pgvector, retrieved with vector,
keyword, or hybrid search, and answered by a local Ollama model. FastAPI provides
an HTTP service, while Streamlit provides an optional interactive UI.

No paid APIs, no API keys, and no ChromaDB are used. PostgreSQL runs in Docker;
Ollama runs locally at `http://localhost:11434`.

## Tech stack

| Concern | Technology |
|---|---|
| HTTP backend | FastAPI + Uvicorn |
| UI | Streamlit |
| Database | PostgreSQL 17 + pgvector (`pgvector/pgvector:pg17`) |
| Database driver | `psycopg[binary]` v3 + `pgvector` |
| Full-text search | PostgreSQL `tsvector`, `ts_rank`, and GIN index |
| Vector search | pgvector cosine distance (`<=>`) and HNSW index |
| Hybrid retrieval | Reciprocal Rank Fusion (RRF) in SQL |
| Embeddings | Local Ollama `nomic-embed-text`, 768 dimensions |
| Chat | Local Ollama `qwen3:8b` |
| PDF parsing | PyMuPDF (`pymupdf`, imported as `fitz`) |
| Configuration | `python-dotenv` + `.env` |
| Evaluation | Golden dataset + pure-Python Hit Rate@5 and MRR helpers |
| HTTP utilities | `httpx`, `python-multipart` |

## Architecture

### 1. End-to-end architecture

```mermaid
flowchart LR
    U[User] --> UI[Streamlit UI]
    U --> API[FastAPI endpoints]
    UI --> S[Shared src services]
    API --> S
    S --> I[PDF ingestion]
    I --> F[PyMuPDF text extraction]
    F --> C[Overlapping chunks]
    C --> E[Ollama nomic-embed-text]
    E --> DB[(PostgreSQL + pgvector)]
    DB --> R[Vector keyword or hybrid retrieval]
    R --> L[Ollama qwen3:8b]
    L --> A[Cited answer and metrics]
    DB --> Q[query_logs]
```

### 2. Hybrid search: vector + keyword → RRF

```mermaid
flowchart LR
    Q[Question] --> V[Vector search]
    Q --> K[Keyword search]
    V --> VR[Vector ranks]
    K --> KR[Keyword ranks]
    VR --> RRF[Reciprocal Rank Fusion in SQL]
    KR --> RRF
    RRF --> T[Top K chunks]
```

For each chunk, SQL computes:

```text
RRF score = 1 / (60 + vector_rank) + 1 / (60 + keyword_rank)
```

A chunk missing from one ranking receives zero for that ranking. Vector search
uses cosine distance (`<=>`); keyword search uses `tsvector`, `plainto_tsquery`,
and `ts_rank`.

### 3. Evaluation harness

```mermaid
flowchart LR
    G[golden_dataset.json] --> E[evals/run_eval.py]
    E --> V[Vector retrieval]
    E --> H[Hybrid retrieval]
    V --> M[Hit Rate@5 MRR and latency]
    H --> M
    M --> T[Markdown comparison table]
```

## Project structure

```text
local-rag-study-buddy/
├── app.py                    # Streamlit UI, search toggle, metrics, citation badge
├── src/
│   ├── config.py             # Environment settings and chunking defaults
│   ├── db.py                 # Connections, migrations, storage, logs, metrics
│   ├── ingest.py             # PDF extraction, chunking, embeddings, inserts
│   ├── rag.py                # Vector/keyword/hybrid search and Ollama chat
│   └── api.py                # FastAPI health, ingest, ask, documents, metrics
├── evals/
│   ├── golden_dataset.json   # question/source/page/reference-answer examples
│   ├── metrics.py            # Pure Hit Rate@K and MRR helpers
│   └── run_eval.py           # Vector vs hybrid benchmark runner
├── tests/
│   ├── test_ingest.py        # Existing chunking tests
│   └── test_evals.py         # Pure evaluation/schema tests
├── conftest.py               # Makes the project root importable under pytest
├── docker-compose.yml        # pgvector/pgvector:pg17, host 5433 -> container 5432
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Prerequisites

- Windows 10/11 with Python 3.10+ on PATH.
- Docker Desktop installed and running with WSL2.
- Ollama installed and running. Pull the two local models:

```powershell
ollama pull qwen3:8b
ollama pull nomic-embed-text
```

PDFs must have a selectable/searchable text layer. Scanned/image-only PDFs must
be OCRed first; this project does not perform OCR. Password-protected or corrupt
PDFs may not open.

## Windows PowerShell setup

Run commands from the project root. Use one command per line; PowerShell 5.1
does not support `&&` or `||` statement separators.

### 1. Create and activate the environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, run this for the current session and activate
again:

```powershell
Set-ExecutionPolicy -Scope Process RemoteSigned
.\.venv\Scripts\Activate.ps1
```

### 2. Configure and start PostgreSQL

```powershell
Copy-Item .env.example .env
docker compose up -d
docker compose ps
```

If `.env` already exists, skip the `Copy-Item` command so your settings are not
overwritten. The default connection uses host port **5433**, database `ragdb`,
and the local development credentials in `.env.example`.

### 3. Run all tests

```powershell
python -m pytest -q
```

The tests do not require a live database or Ollama. The direct equivalent is
`pytest -q` in the activated environment.

### 4. Start the FastAPI service

Use a dedicated PowerShell window and leave it running:

```powershell
uvicorn src.api:app --reload
```

The API is available at `http://localhost:8000`, with interactive documentation
at `http://localhost:8000/docs`.

### 5. Start Streamlit

Use another PowerShell window with the same virtual environment activated:

```powershell
streamlit run app.py
```

Open `http://localhost:8501`. The Streamlit UI calls the shared local services
directly, so it also works when the FastAPI server is not running.

### 6. Run the retrieval benchmark

Index PDFs matching the filenames/pages in `evals/golden_dataset.json`, then run:

```powershell
python evals/run_eval.py
```

The script compares vector-only and hybrid retrieval and prints a Markdown
table. Edit the golden dataset for your own documents.

## HTTP API

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Check PostgreSQL and Ollama connectivity independently |
| POST | `/ingest` | Upload multiple PDFs; return per-file chunk counts and latency |
| POST | `/ask` | Retrieve, generate, verify citations, and log a query |
| GET | `/documents` | List indexed filenames and chunk counts |
| DELETE | `/documents/{filename}` | Delete all chunks for a file |
| GET | `/metrics` | Aggregate query count, latency averages, and citation pass rate |

Example `POST /ask` body:

```json
{
  "question": "What are the main production steps?",
  "search_mode": "hybrid",
  "top_k": 5
}
```

`search_mode` accepts `vector`, `keyword`, or `hybrid`. The response includes
`answer`, `citations`, `sources`, `retrieval_latency_ms`,
`generation_latency_ms`, and `citation_verified`.

## Results & Benchmarks

Run `python evals/run_eval.py` and paste its output here. The table is a template
until a real benchmark has been run against your indexed documents.

| Search mode | Hit Rate@5 (Recall@5) | MRR | Avg retrieval latency (ms) |
|---|---:|---:|---:|
| Vector-only | _Pending benchmark_ | _Pending benchmark_ | _Pending benchmark_ |
| Hybrid (RRF) | _Pending benchmark_ | _Pending benchmark_ | _Pending benchmark_ |

- **Hit Rate@5 / Recall@5:** percentage of evaluation questions whose expected
  source/page appears in the first five results.
- **MRR:** mean reciprocal rank; a result at rank 1 contributes `1`, rank 2
  contributes `1/2`, and a missing result contributes `0`.
- **Latency:** average retrieval time in milliseconds, measured with
  `time.perf_counter()`.

## Database migration and maintenance

`db.init_db()` is idempotent and safe for an existing database. It:

1. Creates the pgvector extension if needed.
2. Creates `doc_chunks` and `query_logs` if needed.
3. Adds `search_vector tsvector` with `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`.
4. Backfills existing rows with `to_tsvector('english', content)`.
5. Creates the HNSW vector index and GIN full-text index.
6. Creates the query-log table and timestamp index.

New inserts populate both `embedding` and `search_vector`. Existing chunks are
not dropped during migration. Avoid `docker compose down -v` unless you
intentionally want to delete all database data.

Useful commands:

```powershell
docker compose ps
docker compose logs postgres
docker compose down
```

## Troubleshooting

| Symptom | What to check |
|---|---|
| `no configuration file provided` | You are not in the folder containing `docker-compose.yml`; `cd` to the project root first. |
| `Could not connect to PostgreSQL` | Start Docker Desktop and run `docker compose up -d`; confirm port 5433 in `docker compose ps`. |
| `password authentication failed` | Check `.env` and the compose credentials; do not delete the volume until the actual error is confirmed. |
| `vector type not found` | Use the current `src/db.py`; extension creation must happen before pgvector registration. |
| `vector <=> double precision[]` | Use the current explicit vector casts in `src/db.py` and `src/rag.py`. |
| `No extractable text found` | Use a searchable PDF or OCR the scanned document first. |
| Ollama chat/CUDA error | Check that Ollama is running, the model is pulled, and your GPU driver/runtime is compatible. |
| `streamlit` or `psycopg` not found | Activate `.venv` and install with `python -m pip install -r requirements.txt`. |

## Local-service notes

This is a production-minded local service, not an internet-facing hardened
deployment. Before exposing it beyond your machine, add authentication, TLS,
request limits, and appropriate secret management. The default configuration
intentionally uses only local services and no API keys.

## License

MIT — use freely for learning and portfolio work.
