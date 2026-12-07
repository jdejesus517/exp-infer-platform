# charts

Helm charts for deploying the platform's services to Kubernetes.

> **Status:** planned. Nothing is implemented yet.

The first chart, for the inference API on a local kind cluster, is planned in
[docs/deploy-inference-api-plan.md](docs/deploy-inference-api-plan.md).

## Planned scope

- A chart for the inference API ([`app/`](../app/)), covering the deployment,
  service, health probes on `/health`, and environment-variable configuration.
- Charts for other deployable components, such as the
  [MCP server](../mcp-server/) and [exporter](../exporter/), as they're built.
- Prometheus scrape configuration for each service's `/metrics` endpoint.

## Conventions

- One chart per service, in its own subfolder (for example `charts/inference-api/`).
- CI runs `helm lint` and renders the templates, in a workflow filtered to
  `charts/**`, following the repo's
  [one-workflow-per-component convention](../README.md#repository-conventions).

## Open questions

- Which Kubernetes cluster to target. This depends on the cloud provider, which
  isn't chosen yet (see [`infra/terraform/`](../infra/terraform/)).
- Whether Prometheus and Grafana are installed from upstream charts or managed
  separately.
