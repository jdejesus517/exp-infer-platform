# infra/kind

A local Kubernetes cluster for the platform, run with
[kind](https://kind.sigs.k8s.io/) (Kubernetes in Docker).

[`cluster.yaml`](cluster.yaml) defines the `infer-platform` cluster:

- 1 control-plane node and 2 worker nodes, all on the pinned node image
  `kindest/node:v1.37.0`.
- Host port `127.0.0.1:8000` mapped to NodePort `30080`, where the inference
  API's Service listens.

[`namespaces.yaml`](namespaces.yaml) defines the `inference-api` namespace,
which enforces the "restricted" Pod Security level. The `charts` CI workflow
applies the same file, so local and CI deployments follow the same rules.

```sh
kind create cluster --config infra/kind/cluster.yaml   # create (from the repo root)
kubectl get nodes                                      # 3 nodes, all Ready
kubectl apply -f infra/kind/namespaces.yaml            # create the namespaces
kind delete cluster --name infer-platform              # tear down
```

Setup (tools and inotify limits) and the deployment steps are in the
[deployment plan](../../charts/docs/deploy-inference-api-plan.md).
