# pipeline

The ingestion pipeline for retrieval-augmented generation (RAG): documents flow
from **Kafka**, are turned into **embeddings**, and are stored in a **vector
store**, so the LLM's answers can be grounded in retrieved documents.

> **Status:** planned for week 9 of the project plan. Nothing is implemented
> yet.

## Planned scope

```
Kafka topic ──> embed documents ──> vector store ──> retrieval (RAG)
```

- Consume documents from a Kafka topic.
- Generate an embedding for each document (or each chunk of one).
- Write the embeddings, with their source text and metadata, to a vector store.

## Conventions

- Self-contained like [`app/`](../app/): its own `Dockerfile`, README, and a CI
  workflow filtered to `pipeline/**` (with `!pipeline/**/*.md`).
- If written in Python, it uses the same tooling as `app/`: uv, Ruff, strict
  mypy, and pytest.

## Open questions

- Which embedding model to use, and where it runs.
- Which vector store to use.
- How Kafka is run locally and in deployment.
- How documents are chunked before embedding.
- Where retrieval happens at request time, for example in the inference API
  ([`app/`](../app/)) before it calls the LLM.
