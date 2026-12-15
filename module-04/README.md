# EventDesk: Advanced RAG

This module improves the actual final Module 3 EventDesk retrieval pipeline. It reuses its annotated synthetic hackathon documents, local Qdrant store, BGE embeddings, Qwen LLM and source-cited response format. A local cross-encoder reranks vector candidates and excludes low-relevance context.

## Deliverables

- [Research setup](KICKOFF.md), committed before measurements
- [Second iteration rationale](ITERATION_2.md)
- [Measured report](REPORT.md), including failed trials and held-out results
- [Frozen labelled benchmark](benchmark_cases.json)
- [Raw results and configuration](results/)
- [Demo script](DEMO.md)

## Run

Install the locked dependencies from `module-03` using `uv sync --locked`. These already include FastEmbed, Qdrant, Streamlit and pytest. Python 3.13 is supported. This module uses the same environment; it does not install another dependency stack.

From `module-04`:

```sh
../module-03/.venv/bin/python -m pytest tests -q
../module-03/.venv/bin/python run_benchmark.py
../module-03/.venv/bin/streamlit run app.py --server.port 8502
```

The first benchmark downloads public ONNX models and builds a separate local Qdrant index in `module-04/storage`. Cached models and database files are ignored by Git. Normal repeated runs need no paid API or key. The original Module 3 application can continue using its own database.

For answer generation, run Ollama locally with `qwen3:4b` on port 11434, as described in [Module 3](../module-03/README.md). Retrieval measurements do not require an LLM. The Streamlit application supports an evidence comparison and real answer generation. It never reads benchmark relevance labels.

The benchmark runs development trials, freezes a threshold, then evaluates separate held-out families with three repetitions. Raw logits are not probabilities. Precision and coverage concern retrieved evidence, not final-answer factual accuracy. A small synthetic dataset and AI-assisted labels limit generalisation.

## Video

Recording and a public/shared video URL are still required. The submission text is prepared outside the repository; replace its pending video line before uploading. No video recording or university submission is automated by this project.
