# exp-infer-platform

[![app CI](https://github.com/jdejesus517/exp-infer-platform/actions/workflows/app.yml/badge.svg?branch=main)](https://github.com/jdejesus517/exp-infer-platform/actions/workflows/app.yml?query=branch%3Amain)
[![charts CI](https://github.com/jdejesus517/exp-infer-platform/actions/workflows/charts.yml/badge.svg?branch=main)](https://github.com/jdejesus517/exp-infer-platform/actions/workflows/charts.yml?query=branch%3Amain)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A learning project: building the pieces of an LLM inference platform end to
end, from the API in front of the model to deployment, observability, and
evaluation.

> **Status:** early. The inference API (`app/`) runs, with a stubbed `/predict`
> that echoes its input, and deploys to a local Kubernetes cluster (kind) with
> its Helm chart (`charts/`). Prometheus, Grafana, and Alertmanager
> (`infra/monitoring/`) monitor the cluster and scrape the API. The other
> components are planned and their folders are placeholders.

## Architecture

```mermaid
flowchart LR
    client([Client]) --> app[Inference API<br/>FastAPI]
    app -.-> llm[(LLM<br/>planned)]
    prom[(Prometheus)] -- scrapes /metrics --> app
    prom -- alerts --> am[Alertmanager]
    prom -. scrapes .-> exporter[GPU exporter<br/>planned]
    grafana[Grafana] -- queries --> prom
    dashboards[API dashboards<br/>planned] -.-> grafana
    mcp[MCP server<br/>planned] -. queries .-> prom
    agent([LLM / agent]) -.-> mcp

    kafka[(Kafka<br/>planned)] -. documents .-> pipeline[RAG pipeline<br/>embeddings, planned]
    pipeline -. writes .-> vstore[(Vector store<br/>planned)]
    app -. retrieves context .-> vstore
```

Solid lines exist today; dotted lines are planned. Grafana runs with the
monitoring stack's built-in Kubernetes dashboards; the API's own dashboards
are planned in [`dashboards/`](dashboards/). The RAG path
shows retrieval from the inference API, but where retrieval happens is still
an open question (see [`pipeline/`](pipeline/)).

## Components

| Folder | What it is | Status |
| --- | --- | --- |
| [`app/`](app/) | FastAPI inference service: `/health`, `/predict`, and Prometheus `/metrics` | Working stub |
| [`mcp-server/`](mcp-server/) | MCP server that exposes the platform's metrics to an LLM | Planned |
| [`exporter/`](exporter/) | Prometheus exporter in Go publishing GPU metrics, used to work out cost per million tokens | Planned (stretch goal) |
| [`dashboards/`](dashboards/) | Grafana dashboards for the platform's metrics | Planned (Grafana itself runs, from `infra/monitoring/`) |
| [`evals/`](evals/) | LLM evaluation suites for quality and regressions | Planned |
| [`pipeline/`](pipeline/) | RAG ingestion: Kafka → embeddings → vector store | Planned (week 9) |
| [`charts/`](charts/) | Helm charts for deploying to Kubernetes | `inference-api` chart working on local kind |
| [`infra/kind/`](infra/kind/) | Local Kubernetes cluster config: 1 control plane, 2 workers | Working |
| [`infra/monitoring/`](infra/monitoring/) | Monitoring: kube-prometheus-stack (Prometheus, Grafana, Alertmanager) | Working on local kind |
| [`infra/terraform/`](infra/terraform/) | Cloud infrastructure as code (cloud provider not chosen yet) | Planned |
| [`.github/workflows/`](.github/workflows/) | CI, one workflow per component | `app` and `charts` workflows in place |

## Quick start

Run the inference API in Docker from the repository root:

```sh
docker build -t inference-api app/
docker run --rm -p 8000:8000 inference-api
```

Then open <http://localhost:8000/docs> for the interactive API docs, or try:

```sh
curl localhost:8000/health
curl -X POST localhost:8000/predict -H 'content-type: application/json' -d '{"prompt": "hello"}'
curl localhost:8000/metrics
```

For local development (tests, linting, type checks), see
[`app/README.md`](app/README.md). To run it on a local Kubernetes cluster
instead, see [`charts/README.md`](charts/README.md).

## Services on the local cluster

Everything the kind cluster exposes, all on `127.0.0.1` only. The host ports
are mapped in [`infra/kind/cluster.yaml`](infra/kind/cluster.yaml).

| Service | URL | Details |
| --- | --- | --- |
| Inference API | <http://localhost:8000> (docs at [`/docs`](http://localhost:8000/docs)) | [`charts/`](charts/) |
| Prometheus | <http://localhost:9090> | [`infra/monitoring/`](infra/monitoring/) |
| Grafana | <http://localhost:3000> (user `admin`, password in a Secret) | [`infra/monitoring/`](infra/monitoring/#reach-the-uis) |
| Alertmanager | <http://localhost:9093> | [`infra/monitoring/`](infra/monitoring/) |

When you expose a new service, add its port mapping and a row here.

## Repository conventions

This is a monorepo, and each component is self-contained in its own folder:

- **Its own build.** A component's `Dockerfile` and `.dockerignore` live in its
  folder, which is the Docker build context (`docker build <folder>/`).
- **Its own dependencies.** Python components have their own `pyproject.toml`
  and `uv.lock`, so each can upgrade on its own schedule.
- **Its own docs.** Each component has a `README.md`, and design notes go in its
  `docs/` folder.
- **Its own CI.** Each component has a workflow at
  `.github/workflows/<component>.yml` whose `paths` filter lists the component's
  folder and the workflow file itself, so CI only runs for what changed. A
  change to only `exporter/`, for example, doesn't run the `app` workflow.
  Markdown-only changes inside a component are excluded too
  (`!<component>/**/*.md`). Add
  the new workflow's status badge to the top of this README and the
  component's README.

Python components share the same tooling:

- [uv](https://docs.astral.sh/uv/) for dependencies, with a committed lockfile
  that Docker builds install from (`uv sync --locked`).
- [Ruff](https://docs.astral.sh/ruff/) for linting and formatting, including
  Google-style docstrings.
- [mypy](https://mypy.readthedocs.io/) in strict mode for type checking.
- [pytest](https://docs.pytest.org/), with tests that pass alone and in any order.

## License

[MIT](LICENSE)
