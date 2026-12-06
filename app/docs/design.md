# FastAPI Inference Service Design

## Purpose

Provide a small HTTP service boundary for a future LLM-backed prediction
implementation. The initial `/predict` handler echoes its input; it does not
call a model or persist data.

## Structure

The service is self-contained under `app/` in the monorepo; all paths below are
relative to the repository root.

- `app/src/main.py` defines the FastAPI application, request/response schemas,
  routes, and Prometheus instrumentation.
- `app/src/config.py` loads service metadata from environment variables using
  the `APP_` prefix.
- `app/tests/` contains endpoint and metrics tests.
- `app/requirements.txt` lists runtime and test dependencies.
- `app/Dockerfile` builds a Python slim image and runs the service as an
  unprivileged user, using `app/` as the build context (with `app/.dockerignore`
  excluding tests and docs). It copies `app/src` to the image's `app` package so the requested
  `uvicorn app.main:app` command resolves.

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

From the `app/` directory, install dependencies with
`pip install -r requirements.txt`, then run
`uvicorn src.main:app --host 0.0.0.0 --port 8000`. Run the tests with `pytest`
(`app/pytest.ini` puts `app/` on the import path).

Build the image from the repository root with `docker build -t inference-api app/`
and run it with `docker run --rm -p 8000:8000 inference-api`. The container
starts with `uvicorn app.main:app --host 0.0.0.0 --port 8000`.

## Future model integration

Replace the echo behavior behind `/predict` with an injected model/client
implementation. Keep request validation, HTTP response shape, health behavior,
and metrics instrumentation independent from provider-specific code.
