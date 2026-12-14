# charts

[![charts CI](https://github.com/jdejesus517/exp-infer-platform/actions/workflows/charts.yml/badge.svg?branch=main)](https://github.com/jdejesus517/exp-infer-platform/actions/workflows/charts.yml?query=branch%3Amain)

Helm charts for deploying the platform's services to Kubernetes.

> **Status:** the inference API chart works on a local
> [kind](https://kind.sigs.k8s.io/) cluster. How it was built, and why, is in
> the [deployment plan](docs/deploy-inference-api-plan.md).

| Chart | Deploys | Status |
| --- | --- | --- |
| [`inference-api/`](inference-api/) | The inference API ([`app/`](../app/)) | Working on local kind |

## Run the inference API on kind

All commands run from the repository root.

### Prerequisites

kind, kubectl, Helm, and Docker, plus raised inotify limits for kind. Install
instructions are in the plan's
[Install the tools](docs/deploy-inference-api-plan.md#install-the-tools)
section.

### Create the cluster

```sh
kind create cluster --config infra/kind/cluster.yaml
kubectl get nodes   # 1 control plane and 2 workers, all Ready
kubectl apply -f infra/kind/namespaces.yaml
```

The cluster is called `infer-platform`, with 1 control-plane node and 2
workers. Host port `127.0.0.1:8000` maps to the chart's NodePort, `30080`;
the other host ports are for the monitoring stack.

The API runs in the `inference-api` namespace, which enforces the "restricted"
Pod Security level. CI creates it from the same manifest, so a chart that
installs locally installs the same way in CI. See
[`infra/kind/`](../infra/kind/).

### Install the monitoring stack

The chart's `values-kind.yaml` turns on a ServiceMonitor, so Prometheus
scrapes the API. That type comes from kube-prometheus-stack, so install the
stack first, as described in [`infra/monitoring/`](../infra/monitoring/#install-on-kind).

### Install

```sh
docker build -t inference-api:0.1.0 app/
kind load docker-image inference-api:0.1.0 --name infer-platform
helm upgrade --install inference-api charts/inference-api -n inference-api \
  -f charts/inference-api/values-kind.yaml --wait
```

Then try it:

```sh
kubectl get pods -n inference-api -o wide   # 2 pods, one on each worker
curl localhost:8000/health
curl -X POST localhost:8000/predict -H 'content-type: application/json' -d '{"prompt": "hello"}'
```

### Deploy a code change

Build the image under a **new tag** and pass it to Helm:

```sh
docker build -t inference-api:0.1.1 app/
kind load docker-image inference-api:0.1.1 --name infer-platform
helm upgrade inference-api charts/inference-api -n inference-api \
  -f charts/inference-api/values-kind.yaml --set image.tag=0.1.1 --wait
```

Rebuilding and loading the *same* tag changes nothing: the Deployment's spec
is unchanged, so Kubernetes doesn't replace the running pods.

### Check a rollout doesn't drop requests

[`scripts/probe.sh`](scripts/probe.sh) sends a request every 50 ms until a stop
file appears, then reports the results. It exits non-zero if any request
failed:

```sh
charts/scripts/probe.sh /tmp/probe.stop & probe=$!
helm upgrade ...            # or kubectl drain, kubectl delete pod, ...
touch /tmp/probe.stop; wait "$probe"
```

### Roll back, uninstall, tear down

```sh
helm history inference-api -n inference-api           # list revisions
helm rollback inference-api -n inference-api --wait   # back to the previous revision
helm uninstall inference-api -n inference-api         # remove the release
kind delete cluster --name infer-platform
```

## Configuration

Common values in [`inference-api/values.yaml`](inference-api/values.yaml);
[`values-kind.yaml`](inference-api/values-kind.yaml) switches the Service to
NodePort `30080` and turns on the ServiceMonitor.

| Value | Default | Purpose |
| --- | --- | --- |
| `replicaCount` | `2` | Number of pods, spread across nodes where possible |
| `image.repository` / `image.tag` | `inference-api` / the chart's `appVersion` | Image to run |
| `config.name` / `config.version` | `LLM Inference API` / the image tag | Passed to the app as `APP_NAME` and `APP_VERSION` |
| `service.type` / `service.nodePort` | `ClusterIP` / none | How the API is exposed |
| `resources` | 100m CPU and 128Mi requested, 256Mi memory limit | Pod resources; no CPU limit |
| `preStopSleepSeconds` | `5` | Keeps a stopping pod serving until it's out of rotation, so rollouts don't drop requests |
| `podDisruptionBudget.maxUnavailable` | `1` | At most 1 pod down at a time during node drains, so a drain never takes every replica |
| `serviceMonitor.enabled` / `serviceMonitor.interval` | `false` / `30s` | A Prometheus Operator ServiceMonitor that scrapes `/metrics`. Needs the operator's CRDs ([`infra/monitoring/`](../infra/monitoring/)) |

The pods meet Kubernetes' "restricted" Pod Security level: non-root UID 10001,
read-only root filesystem, no Linux capabilities, and the default seccomp
profile.

## CI

The [`charts` workflow](../.github/workflows/charts.yml) runs when `charts/`,
`app/`, `infra/kind/`, or `infra/monitoring/` changes (ignoring Markdown). It
lints and renders the chart and the monitoring stack's values, then creates
the same 3-node kind cluster in GitHub Actions. It installs the monitoring
stack, then the chart into the `inference-api` namespace, created from the
same manifest as local setup, which enforces the "restricted" Pod Security
level. Then it checks:

- `/health`, `/predict`, and `/metrics` respond;
- Prometheus scrapes both API pods, has their request metrics, and has no
  target down;
- the 2 replicas run on different workers;
- draining the API's pods from both workers at once leaves one replica
  serving, because the disruption budget refuses the second eviction;
- a rolling upgrade and a rollback each finish with no failed requests.

## Conventions

- One chart per service, in its own subfolder (for example `charts/inference-api/`).
- A `values-kind.yaml` per chart for the local cluster, keeping `values.yaml`
  suitable for any cluster.
- Bump the chart's `version` when its templates or defaults change, and
  `appVersion` when it should deploy a new app version by default.

## Open questions

- Which cloud Kubernetes service to target. This depends on the cloud
  provider, which isn't chosen yet (see [`infra/terraform/`](../infra/terraform/)).
