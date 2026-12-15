# EPAM - Generative AI for Software Development

Assignments for the Generative AI for Software Development course.

Author: Aliaskar Avgust

## Module 01 - Course Introduction

- [Research on Generative AI applications](module-01/research.md): five application cases, business value, technical challenges, weak points, and existing implementations with official links.
- [Generative AI vocabulary](module-01/vocabulary.md): 20 terms connected to the research.
- [Resource access check](module-01/resource-access.md): confirmed access and outstanding VPN-related checks.
- [Vocabulary relationship graphs](module-01/vocabulary-graph.html): separate explicit and implicit usage frequencies, a complete frequency table, and supporting evidence. Download the file and open it in a browser; GitHub's file view shows its source.
- [Graph data](module-01/graph-data.json) and [reproduction script](module-01/build_graph.py): run `python3 module-01/build_graph.py` from the repository root; no extra packages are required.

## Module 03 - Retrieval-Augmented Generation

- [EventDesk](module-03/README.md): a local RAG assistant for fictional student hackathon documents, with real embeddings, persistent Qdrant vector search, an LLM client and a Streamlit interface.
- [Dataset](module-03/data/README.md), [evaluation](module-03/evaluation/README.md) and [demo guide](module-03/DEMO.md).

## Module 4: Advanced RAG

[Improved EventDesk](module-04/README.md), [research protocol](module-04/KICKOFF.md), and [measured report](module-04/REPORT.md). Local cross-encoder reranking is evaluated against the unchanged final Module 3 baseline.
