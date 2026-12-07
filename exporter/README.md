# exporter

A custom Prometheus exporter for metrics the inference API doesn't expose
itself.

> **Status:** planned. Nothing is implemented yet.

## Planned scope

- Metrics from outside the API process, such as GPU utilization and memory, or
  model-server statistics, exposed on a `/metrics` endpoint for Prometheus to
  scrape.
- Metric names and labels designed to sit alongside the API's
  `http_requests_total` and `http_request_duration_seconds`.

## Conventions

- Self-contained like [`app/`](../app/): its own `Dockerfile`, `pyproject.toml`,
  `uv.lock`, README, and a CI workflow filtered to `exporter/**`.
- If written in Python, it uses the same tooling as `app/`: uv, Ruff, strict
  mypy, and pytest.

## Open questions

- Which metrics are worth collecting depends on how the model is served,
  which isn't decided yet.
