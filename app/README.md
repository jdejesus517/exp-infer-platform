# FastAPI Inference Service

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

## Run locally

All commands below are run from this directory (`app/`):

```sh
pip install -r requirements.txt
uvicorn src.main:app --host 0.0.0.0 --port 8000
```

Visit `http://localhost:8000/docs` for the interactive API documentation.

Run tests with:

```sh
pytest
```

## Run with Docker

This directory is the Docker build context. From the repository root:

```sh
docker build -t inference-api app/
docker run --rm -p 8000:8000 inference-api
```

The image uses a slim Python base and runs Uvicorn as a non-root user.

See [the design doc](docs/design.md) for the architecture and implementation
notes.
