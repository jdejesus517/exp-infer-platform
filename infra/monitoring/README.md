# infra/monitoring

[![charts CI](https://github.com/jdejesus517/exp-infer-platform/actions/workflows/charts.yml/badge.svg?branch=main)](https://github.com/jdejesus517/exp-infer-platform/actions/workflows/charts.yml?query=branch%3Amain)

Monitoring for the platform:
[kube-prometheus-stack](https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack)
installed with Helm, configured by the values files here.

> **Status:** working on the local kind cluster. How it was set up, and why,
> is in the [monitoring plan](docs/monitoring-plan.md).

Every component is on:

- **Prometheus**, which scrapes the inference API, the nodes, the Kubernetes
  objects, and the control plane (API server, scheduler, controller manager,
  etcd, kube-proxy, CoreDNS);
- **Alertmanager**, with the stack's default alert rules;
- **Grafana**, with the stack's built-in Kubernetes dashboards;
- the **Prometheus Operator**, **node-exporter** (one per node), and
  **kube-state-metrics**.

| File | Purpose |
| --- | --- |
| [`values.yaml`](values.yaml) | Settings for any cluster: Prometheus picks up ServiceMonitors, PodMonitors, and rules from every namespace |
| [`values-kind.yaml`](values-kind.yaml) | Exposes Prometheus, Grafana, and Alertmanager on the NodePorts that kind maps to host ports |

## Install on kind

From the repository root, on the cluster from [`infra/kind/`](../kind/)
(created, with `namespaces.yaml` applied):

```sh
helm upgrade --install monitoring \
  oci://ghcr.io/prometheus-community/charts/kube-prometheus-stack \
  --version 96.2.1 -n monitoring \
  -f infra/monitoring/values.yaml -f infra/monitoring/values-kind.yaml \
  --wait --timeout 10m
kubectl get pods -n monitoring   # every pod Running, one node-exporter per node
```

Install the stack **before** the inference API: the API chart's
`values-kind.yaml` turns on its ServiceMonitor, whose type comes from the
stack's CRDs.

The `monitoring` namespace is labelled "privileged", because node-exporter
reads each node's metrics through host networking, host processes, and host
mounts. See [`namespaces.yaml`](../kind/namespaces.yaml).

## Reach the UIs

| Service | URL |
| --- | --- |
| Prometheus | <http://localhost:9090> |
| Grafana | <http://localhost:3000> |
| Alertmanager | <http://localhost:9093> |

They listen on `127.0.0.1` only. Log in to Grafana as `admin`, with the
password the chart generated:

```sh
kubectl get secret -n monitoring monitoring-grafana \
  -o jsonpath='{.data.admin-password}' | base64 -d; echo
```

Nothing is persisted: metrics, alerts, and Grafana changes live on the pods
and are lost when they restart.

## Check it's healthy

- **Prometheus → Status → Targets:** every target `UP`, including the
  inference API's 2 pods.
- **Alertmanager:** only `Watchdog` firing. It always fires, to show alerting
  works end to end.
- A query for the API, in Prometheus or Grafana's Explore:

  ```promql
  sum by (handler, status) (rate(http_requests_total{namespace="inference-api"}[5m]))
  ```

## Scrape a service

Give the service's chart a `ServiceMonitor` that selects its Service, as
[`charts/inference-api`](../../charts/inference-api/templates/servicemonitor.yaml)
does. Prometheus picks up monitors from any namespace, without labels for this
release.

## Upgrade and uninstall

To change settings, edit the values files and run the install command again.

To move to a new chart version, change `--version` here and `STACK_VERSION` in
the [`charts` workflow](../../.github/workflows/charts.yml), and read the
chart's
[upgrade notes](https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack#upgrading-chart)
first. `helm upgrade` doesn't upgrade CRDs, so a version with CRD changes
needs them applied separately, as the notes describe.

```sh
helm uninstall monitoring -n monitoring
```

Uninstalling leaves the stack's CRDs in the cluster
(`kubectl get crd | grep monitoring.coreos.com`). On kind it's simpler to
delete the cluster.

## CI

The [`charts` workflow](../../.github/workflows/charts.yml) runs when anything
here changes (ignoring Markdown). It renders the stack with these values,
installs it into the CI kind cluster before the inference API, and checks
through Prometheus that both API targets are up, the API's request metrics
are there, and no target is down.
