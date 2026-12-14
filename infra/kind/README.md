# infra/kind

A local Kubernetes cluster for the platform, run with
[kind](https://kind.sigs.k8s.io/) (Kubernetes in Docker).

[`cluster.yaml`](cluster.yaml) defines the `infer-platform` cluster:

- 1 control-plane node and 2 worker nodes, all on the pinned node image
  `kindest/node:v1.37.0`.
- Host ports mapped to NodePorts, listening on `127.0.0.1` only:

  | Host port | NodePort | Service |
  | --- | --- | --- |
  | `8000` | `30080` | Inference API ([`charts/inference-api`](../../charts/inference-api/)) |
  | `9090` | `30090` | Prometheus ([`infra/monitoring`](../monitoring/)) |
  | `3000` | `30030` | Grafana |
  | `9093` | `30093` | Alertmanager |

  kind can't add port mappings to a running cluster: after changing them,
  delete and recreate it.
- The control plane's metrics served on every interface. kubeadm binds the
  scheduler, controller manager, etcd metrics, and kube-proxy metrics to
  `127.0.0.1`, where Prometheus can't reach them: their targets would show as
  down and fire the stack's default alerts. Binding them to every interface is
  safe here because the cluster is only reachable from this machine. kind
  generates kubeadm's `v1beta4` config, where `extraArgs` is a list of
  `name`/`value` pairs.

[`namespaces.yaml`](namespaces.yaml) defines the platform's namespaces, each
with an explicit Pod Security level: `inference-api` enforces "restricted",
and `monitoring` is "privileged" for node-exporter. The `charts` CI workflow
applies the same file, so local and CI deployments follow the same rules.

```sh
kind create cluster --config infra/kind/cluster.yaml   # create (from the repo root)
kubectl get nodes                                      # 3 nodes, all Ready
kubectl apply -f infra/kind/namespaces.yaml            # create the namespaces
kind delete cluster --name infer-platform              # tear down
```

Setup (tools and inotify limits) and the deployment steps are in the
[deployment plan](../../charts/docs/deploy-inference-api-plan.md); the
monitoring setup is in the [monitoring plan](../monitoring/docs/monitoring-plan.md).
