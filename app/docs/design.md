# FastAPI Inference Service Design

## Purpose

Provide a small HTTP service boundary for a future LLM-backed prediction
implementation. The initial `/predict` handler echoes its input; it does not
call a model or persist data.

## Structure

The service is self-contained under `app/` in the monorepo; all paths below are
relative to the repository root.

- `app/src/inference_api/` is the service package (src layout).
  - `main.py` defines the FastAPI application, request/response schemas,
    routes, and Prometheus instrumentation.
  - `config.py` loads service metadata from environment variables using the
    `APP_` prefix.
- `app/tests/` contains endpoint and metrics tests. They import the installed
  `inference_api` package, the same way the container runs it.
- `app/pyproject.toml` declares runtime dependencies and a `dev` dependency
  group for test tools, and holds the pytest configuration. `app/uv.lock` pins
  every package version; `app/.python-version` pins Python 3.14.
- `app/Dockerfile` is a two-stage build using `app/` as the build context
  (`app/.dockerignore` excludes tests and docs). The build stage installs
  dependencies with `uv sync --locked --no-dev`, in a cached layer separate
  from the source, then installs the package itself. The runtime stage is a
  clean `python:3.14-slim` image containing only the virtualenv, with no uv or
  source tree, and runs as an unprivileged user with a fixed numeric ID
  (`USER 10001:10001`). Kubernetes' `runAsNonRoot` check can only verify a
  numeric user, so CI fails if `USER` is ever set by name or to root. The
  service writes nothing to disk, so it runs with a read-only root filesystem
  and no Linux capabilities; the CI smoke test runs the container that way.

## API

| Method | Path | Behavior |
| --- | --- | --- |
| GET | `/health` | Returns `{"status": "ok"}`. |
| POST | `/predict` | Accepts `{"prompt": "..."}` and returns `{"response": "<prompt>"}`. Invalid or missing prompts are rejected by request validation. |
| GET | `/metrics` | Exposes Prometheus metrics from `prometheus-fastapi-instrumentator`, including request counts and request duration. The request counter's status-code label allows errors (4xx/5xx) to be distinguished. |

## Configuration

`APP_NAME` sets the API title and defaults to `LLM Inference API`.
`APP_VERSION` sets the API version and defaults to `0.1.0`. No `.env` file
is required; values are read from the process environment.

## Local development and deployment

From the `app/` directory, run `uv sync` to create the virtualenv from
`uv.lock`, then `uv run uvicorn inference_api.main:app --host 0.0.0.0 --port 8000`.
Run the tests with `uv run pytest`, lint and format with Ruff
(`uv run ruff check .`, `uv run ruff format .`), and type-check with
`uv run mypy src tests` (strict mode with the Pydantic plugin).

Build the image from the repository root with `docker build -t inference-api app/`
and run it with `docker run --rm -p 8000:8000 inference-api`. The container
starts with `uvicorn inference_api.main:app --host 0.0.0.0 --port 8000`, so
the module path is the same locally and in the image.

Because the Dockerfile uses `uv sync --locked`, the build fails if
`pyproject.toml` has changed without `uv.lock` being regenerated. Local runs,
CI, and the image therefore always use the same pinned dependency versions.

## Future model integration

Replace the echo behavior behind `/predict` with an injected model/client
implementation. Keep request validation, HTTP response shape, health behavior,
and metrics instrumentation independent from provider-specific code.
