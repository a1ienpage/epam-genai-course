# EventDesk

EventDesk answers questions about a fictional student hackathon using a local collection of event documents. It retrieves relevant passages, sends them with the original question to an LLM and shows the answer alongside its sources. The goal is to make rules and exceptions easier to find without inventing missing details.

**Demo video:** recording pending. The shared link must be added here before submission.

## Scope and design

The intended user is a participant looking for registration conditions, team rules, schedules or venue information. An organiser could use the same approach with an authorised real knowledge base. This version uses synthetic English documents so that the repository and demo contain no private information.

```mermaid
flowchart LR
    A[Annotated Markdown] --> B[Section-based chunks]
    B --> C[Local embedding model]
    C --> D[(Local Qdrant: vectors + text + metadata)]
    Q[Question: Streamlit or CLI] --> E[Query embedding]
    E --> D
    D --> R[Up to 50 dense candidates above threshold]
    R --> F[BM25 + rank fusion + related sections: up to 5 passages]
    Q --> G[Original question + retrieved context]
    F --> G
    G --> H[LLM client]
    H --> I[Answer + validated source identifiers]
```

### Components

| Component | Implementation and reason |
| --- | --- |
| Source data | 15 annotated Markdown documents; see [dataset notes](data/README.md) |
| Chunking | Split at section headings; 170-word maximum body, 25-word overlap for long sections; include title and heading |
| Embeddings | `BAAI/bge-small-en-v1.5` through FastEmbed, a local ONNX model with 384 dimensions |
| Database | Qdrant's persistent local mode through `qdrant-client`, cosine similarity, text and metadata in payloads |
| Retrieval | Embed the question, retrieve up to 50 cosine candidates with score ≥ 0.45, combine dense and BM25 ranks, retain up to five passages with related-section context |
| Generation | Local Ollama and `qwen3:4b` by default; HTTP client also supports configured OpenAI-compatible and DIAL endpoints |
| Output control | Context-only system prompt, JSON answer format, source identifier validation and explicit refusal |
| Interfaces | Streamlit app and `python -m eventdesk` CLI |
| Evaluation | Separate annotated questions, real retrieval results and optional end-to-end results |

Qdrant runs inside the Python process and persists to `storage/qdrant/`. It is a real local vector database, without a separate server or Docker container. It is suitable for a single-user prototype. Stop the Streamlit app before using CLI commands that open the same storage directory.

The local LLM and embedding model are separate models. RAG supplies context during a request; it does not train or fine-tune the LLM. BM25 supplements real vector search; it does not replace embeddings. Only cosine-qualified candidates participate in keyword ranking. The ranks are combined using reciprocal rank fusion with a constant of 60. Within the final five-passage budget, up to two other qualifying sections from the leading document are retained to avoid losing related facts across chunks.

## Run locally

Requirements: Python 3.11 or newer, [uv](https://docs.astral.sh/uv/getting-started/installation/), and [Ollama](https://ollama.com/download). Internet is needed for the initial package and model downloads. The default LLM download is approximately 2.5 GB. A 16 GB Apple Silicon Mac is the development machine; other hardware can have different latency.

From this directory:

```bash
uv sync --locked
```

Start Ollama, either using its application or `ollama serve` in another terminal. Download the model once:

```bash
ollama pull qwen3:4b
```

Build the index and run the app:

```bash
uv run python -m eventdesk ingest
uv run streamlit run app.py
```

Open [http://127.0.0.1:8501](http://127.0.0.1:8501). After the first model downloads, the default pipeline can run without an external model API or EPAM VPN. Models and the index are intentionally excluded from Git; the ingestion command rebuilds the index from committed source files.

The included `start.sh` is a convenience launcher. It checks dependencies, starts a local Ollama service if needed, downloads the selected model when missing, builds an absent index and starts Streamlit. A project-local Ollama executable under `.tools/ollama/` is also supported, but the executable is not part of the repository.

### CLI

Stop Streamlit before these commands to release its database lock:

```bash
uv run python -m eventdesk inspect
uv run python -m eventdesk search "Can I apply alone and find teammates?"
uv run python -m eventdesk ask "Where and when is the RAG workshop?"
uv run python -m eventdesk evaluate --retrieval-only --output evaluation/retrieval-latest.json
uv run python -m eventdesk evaluate --output evaluation/latest.json
uv run pytest -q
EVENTDESK_LIVE_TESTS=1 uv run pytest -q
EVENTDESK_LIVE_TESTS=1 EVENTDESK_LLM_TESTS=1 uv run pytest -q
```

The normal test suite excludes model-dependent tests. `EVENTDESK_LIVE_TESTS=1` adds the real embedding test; `EVENTDESK_LLM_TESTS=1` adds three regression tests against the running local LLM. Tests use temporary databases and controlled HTTP responses where appropriate; evaluation uses the actual configured embeddings, database and, unless `--retrieval-only` is set, LLM. For a new evaluation run, use an output name such as `evaluation/latest.json` to preserve the committed reports.

### Configuration

Copy `.env.example` to `.env` only if settings need to change. Real `.env` files are ignored by Git. `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY` select the generation service. An OpenAI-compatible base URL includes its `/v1` prefix when the provider requires it. A DIAL base URL is the service root; `LLM_MODEL` is the assigned deployment name. Access and model availability must be checked with that provider. Restart Streamlit after changing environment settings.

`EMBEDDING_MODEL` selects the encoder; changing it requires a rebuild. `TOP_K` and `MIN_SCORE` control retrieval. The similarity threshold is a prototype setting, not a calibrated confidence score. The source-data fingerprint also prevents silently querying an outdated index after documents change.

`RETRIEVAL_MODE=hybrid` is the default. Set it to `dense` to compare plain top-k vector retrieval with the current generation prompt. The initial baseline used dense retrieval and the separately saved initial prompt.

The local Ollama configuration is the one used for the recorded runtime evaluation. Remote provider paths have HTTP contract tests; they have not been verified against a live DIAL or CodeMie account.

## Grounding and limitations

- The model receives the original question and retrieved text, not the full dataset or evaluation answers.
- Each answer must cite identifiers from the retrieved passages. Unknown identifiers, missing citations for an answer, malformed JSON and truncated generations are rejected. A valid identifier does **not** prove that the passage supports every claim; factual checking remains necessary.
- A question with no qualifying passages bypasses the LLM. When retrieved passages are insufficient, the model is instructed to refuse. Model-based refusal can still fail.
- The app cannot register people, approve exceptions, contact organisers or decide real EPAM course policy. All hackathon details are fictional.
- Source passages and questions are treated as untrusted data in the prompt. There are no shell tools or arbitrary file-access tools available to the LLM. This reduces exposure but does not eliminate prompt injection.
- English is the supported dataset and evaluation language. There is no claim of validated multilingual performance.
- This is a single-user local prototype without authentication, concurrent-user guarantees, OCR, live document updates or production-scale benchmarking.
- A remote LLM configuration sends the question and retrieved text to that provider. Local storage alone does not make remote generation private.
- Retrieval can miss the right section or prefer a related deadline. The baseline is recorded rather than presented as perfect retrieval.

## Evaluation and next module

The [20 development questions](evaluation/questions.json) cover ordinary rules, exceptions, a room update, missing information, an out-of-scope course question and an instruction to invent a team limit. Source relevance and expected answers were annotated separately from the indexed documents.

The baseline report records retrieval recall against the expected document identifiers, answerability agreement, simple phrase checks, errors and individual outputs. Phrase checks are lexical heuristics, not an accuracy score. This is a small development set used while building the prototype, not an independent benchmark. See [evaluation notes](evaluation/README.md) for actual runs and limits.

The first dense-only run revealed wrong deadline selection, a contradictory outage answer and missing context for a combined GPU/API question. The final version adds hybrid candidate ranking, related-section context and a refined system prompt. Both initial and final outputs are retained, including failures.

For Module 4, retain the current version as a baseline and compare a justified improvement such as cross-encoder reranking, query decomposition or different chunking. Use additional held-out questions and section-level relevance labels. Measure both retrieval and answer quality, and record latency and configuration changes.

## Assignment evidence

| Step | Repository artifact |
| --- | --- |
| 1. Project description | This file: concept, architecture, data, requirements and limitations |
| 2. Source dataset | `data/knowledge/*.md`, `data/README.md` |
| 3. Local vector database | `eventdesk/store.py`, reproducible `ingest` command |
| 4. Embeddings client | `eventdesk/embeddings.py` |
| 5. Database ingestion | `EventDesk.ingest()` in `eventdesk/service.py` |
| 6. LLM client | `eventdesk/llm.py` |
| 7. UI | `app.py` and `eventdesk/__main__.py` |
| 8. Complete RAG pipeline | `eventdesk/service.py`, evaluation outputs |
| 9. Commented demonstration | Shared video link at the top of this file; see `DEMO.md` |

AI assistance was used to prepare the code, synthetic dataset and documentation. Runtime checks and model outputs are recorded separately; the author remains responsible for reviewing and explaining the submitted project.

## Technical references

- [Qdrant Python client and local mode](https://github.com/qdrant/qdrant-client): persistent vector storage without a separate server.
- [FastEmbed and Qdrant](https://qdrant.tech/documentation/fastembed/fastembed-semantic-search/): local embedding generation and vector search.
- [BGE small English model](https://huggingface.co/BAAI/bge-small-en-v1.5): encoder family used by the FastEmbed ONNX artifact.
- [Ollama chat API](https://docs.ollama.com/api/chat): local generation request and response format.
- [rank-bm25](https://github.com/dorianbrown/rank_bm25): lexical scoring of the cosine-qualified candidate passages.
