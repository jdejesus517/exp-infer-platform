# Build context is this directory (app/):  docker build -t inference-api app/

# ---- Build stage: resolve and install dependencies from uv.lock ----
FROM python:3.14-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.6 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /service

# Dependencies first, in their own cached layer. --locked fails the build if
# uv.lock is out of date with pyproject.toml.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    uv sync --locked --no-dev --no-install-project

# Then the service itself, installed as a regular (non-editable) package.
COPY . .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-editable

# ---- Runtime stage: only the virtualenv, no uv or source tree ----
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/service/.venv/bin:$PATH"

# Fixed numeric IDs: Kubernetes' runAsNonRoot check can only verify a numeric
# USER, and the Helm chart sets runAsUser/runAsGroup to the same values.
ARG APP_UID=10001
ARG APP_GID=10001
RUN groupadd --system --gid "${APP_GID}" app \
    && useradd --system --uid "${APP_UID}" --gid app --no-create-home app

COPY --from=builder /service/.venv /service/.venv

WORKDIR /service
USER ${APP_UID}:${APP_GID}

EXPOSE 8000

CMD ["uvicorn", "inference_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
