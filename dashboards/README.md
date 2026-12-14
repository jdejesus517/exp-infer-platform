# dashboards

Grafana dashboards for the platform's metrics.

> **Status:** planned. Nothing is implemented yet.

## Planned scope

- An inference API dashboard built on the metrics it already exposes at
  `/metrics`: request rate, latency by handler, and error rate (4xx/5xx).
- Panels for the [exporter's](../exporter/) metrics once it exists.
- Model-level metrics (for example tokens, model latency) once `/predict` calls
  a real LLM.

## Conventions

- Dashboards are stored as Grafana JSON, one file per dashboard, so they can be
  reviewed in pull requests and provisioned automatically.
- Each dashboard uses a Prometheus data source variable instead of a hard-coded
  data source, so it works in any environment.

## Open questions

- How dashboards get into Grafana. Grafana now runs as part of
  kube-prometheus-stack ([`infra/monitoring/`](../infra/monitoring/)), whose
  dashboard sidecar loads dashboards from ConfigMaps labelled
  `grafana_dashboard: "1"`; that's how its built-in dashboards are loaded. The
  open part is where those ConfigMaps come from: this folder's JSON, packaged
  by a chart, or generated some other way.
