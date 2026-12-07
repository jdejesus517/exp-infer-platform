# mcp-server

An [MCP](https://modelcontextprotocol.io/) server that exposes the platform's
metrics to an LLM, so an assistant or agent can answer questions such as "what's
the API's error rate in the last hour?"

> **Status:** planned. Nothing is implemented yet.

## Planned scope

- Tools that query Prometheus for the platform's metrics, such as request rate,
  latency, and error rate per endpoint, and return results an LLM can read.
- Read-only access: the server reports on the platform and never changes it.

## Conventions

- Self-contained like [`app/`](../app/): its own `Dockerfile`, `pyproject.toml`,
  `uv.lock`, README, and a CI workflow filtered to `mcp-server/**`.
- If written in Python, it uses the same tooling as `app/`: uv, Ruff, strict
  mypy, and pytest.

## Open questions

- Which MCP transport to support (local stdio, HTTP, or both).
- Whether tools expose fixed queries only, or allow arbitrary PromQL.
