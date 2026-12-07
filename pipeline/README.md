# pipeline

Data and batch pipelines for the platform.

> **Status:** planned. Nothing is implemented yet, and the scope is still open.

## Planned scope

- Batch jobs that support the rest of the platform, for example preparing
  datasets for the [evals](../evals/).

## Conventions

- Self-contained like [`app/`](../app/): its own `pyproject.toml`, `uv.lock`,
  README, a `Dockerfile` if it runs as a container, and a CI workflow filtered
  to `pipeline/**`.
- If written in Python, it uses the same tooling as `app/`: uv, Ruff, strict
  mypy, and pytest.

## Open questions

- What the pipeline processes, how often it runs, and what triggers it.
