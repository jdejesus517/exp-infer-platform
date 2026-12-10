# FastAPI Inference Service

[![app CI](https://github.com/jdejesus517/exp-infer-platform/actions/workflows/app.yml/badge.svg?branch=main)](https://github.com/jdejesus517/exp-infer-platform/actions/workflows/app.yml?query=branch%3Amain)

Minimal FastAPI service scaffold for a future LLM integration. The prediction
endpoint currently echoes the submitted prompt.

## Endpoints

- `GET /health` returns `{"status": "ok"}`.
- `POST /predict` accepts `{"prompt": "..."}` and returns
  `{"response": "<prompt>"}`.
- `GET /metrics` exposes Prometheus request-count and latency metrics.
  Request status-code labels distinguish failed requests (4xx/5xx).

## Configuration

Settings are read from environment variables:

| Variable | Default | Description |
| --- | --- | --- |
| `APP_NAME` | `LLM Inference API` | FastAPI application title |
| `APP_VERSION` | `0.1.0` | FastAPI application version |

## Dependencies

Dependencies are managed with [uv](https://docs.astral.sh/uv/):

- `pyproject.toml` declares runtime dependencies, plus test tools (`pytest`,
  and `httpx2` for FastAPI's `TestClient`) in the `dev` group.
- `uv.lock` pins exact versions of everything. Commit it.
- `.python-version` pins Python 3.14, the same version as the Docker image.

To add or change a dependency, use `uv add <pkg>` (or `uv add --dev <pkg>`),
which updates both files. If you edit `pyproject.toml` by hand, run `uv lock`
afterwards; the Docker build fails if `uv.lock` is out of date.

## Run locally

All commands below are run from this directory (`app/`):

```sh
uv sync                     # create .venv with runtime + dev dependencies
uv run uvicorn inference_api.main:app --host 0.0.0.0 --port 8000
```

Visit `http://localhost:8000/docs` for the interactive API documentation.

Run tests with:

```sh
uv run pytest
```

## Testing conventions

- **Each test stands alone.** It must pass when run by itself
  (`uv run pytest tests/test_main.py::test_name`) or in any order. Never rely
  on state left behind by another test.
- **The name says what is checked:** the behavior, the condition, and the
  expected result, such as `test_predict_requires_prompt`. pytest prints names
  in failure output, so a failing test should explain itself from its name.
- **A docstring says why,** when the name can't: the scenario, why these inputs,
  the bug it guards against (link the issue), or non-obvious setup. Skip
  docstrings that only restate the name. Ruff doesn't require docstrings in
  `tests/`, because it can only check that one exists, not that it's useful.
- **Name cases and groups.** Give parametrized cases readable labels with
  `ids=[...]`, and group related tests in a `Test...` class so names stay short.
  If a test needs a very long name, it's probably checking too much; split it.
- **Prometheus metrics are global.** The `/metrics` registry is shared by every
  test in the session, so absolute counts depend on what ran earlier. Metrics
  tests read `/metrics` before and after making their own requests, and assert
  the exact increase. Don't assert absolute values, and don't only check that a
  series exists: other tests create the same series, and a metric's `# HELP`
  line appears even before anything is recorded.

## Linting, formatting, and type checks

Lint, format, and type-check with [Ruff](https://docs.astral.sh/ruff/) and
[mypy](https://mypy.readthedocs.io/) (both configured in `pyproject.toml`):

```sh
uv run ruff check .          # lint (add --fix to auto-fix)
uv run ruff format .         # format
uv run mypy src tests        # type-check (strict mode, Pydantic plugin)
```

Code in `src/` uses [Google-style docstrings](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings),
enforced by Ruff's `D` rules. Tests follow the [testing conventions](#testing-conventions)
instead. Route docstrings and
`Field(description=...)` text appear in the generated API docs at `/docs`, so
write them for API users.

## Run with Docker

This directory is the Docker build context. From the repository root:

```sh
docker build -t inference-api app/
docker run --rm -p 8000:8000 inference-api
```

The build installs dependencies from `uv.lock` (without dev tools) in a build
stage, then copies only the virtualenv into a slim Python 3.14 runtime image,
which runs Uvicorn as the non-root user `app` with the fixed ID `10001:10001`.
The container also runs with a read-only root filesystem and no Linux
capabilities, which is how Kubernetes will run it; CI checks both.

See [the design doc](docs/design.md) for the architecture and implementation
notes.
