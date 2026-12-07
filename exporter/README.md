# exporter

A Prometheus exporter, written in Go, that publishes **GPU metrics** for the
platform. Combined with token throughput, these metrics are what make it
possible to calculate the platform's **cost per million tokens**.

> **Status:** planned, as a stretch goal. Nothing is implemented yet.

## Planned scope

- Expose GPU metrics, such as utilization and memory, on a `/metrics` endpoint
  for Prometheus to scrape, alongside the inference API's own metrics.
- Make the metrics usable for cost: GPU time, paired with how many tokens the
  model produced in that time, gives cost per million tokens.
- The metrics reach the [dashboards](../dashboards/), and an LLM through the
  [MCP server](../mcp-server/), since both read from Prometheus.

## Conventions

- Self-contained like [`app/`](../app/): its own `Dockerfile`, README, and a CI
  workflow filtered to `exporter/**` (with `!exporter/**/*.md`).
- Standard Go tooling instead of the Python stack used in `app/`: a `go.mod`
  module, `gofmt`, `go vet`, and `go test`, all run in CI.
- Metrics exposed with the official Prometheus Go client library.

## Open questions

- Which GPU metrics to publish, and how they're read from the GPU.
- Where cost per million tokens is calculated from these metrics: a Prometheus
  recording rule, a dashboard query, or elsewhere.
- Where the other inputs come from: token counts (for example, from the
  inference API or the model server) and the GPU's hourly price.
