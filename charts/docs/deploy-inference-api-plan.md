# Plan: deploy the inference API to Kubernetes

> **Status:** done (December 2026). All eight steps are complete; how to use
> the result is in the [charts README](../README.md). Follow-up work is under
> [Later](#later).

**Goal:** run the inference API ([`app/`](../../app/)) on a local Kubernetes
cluster, installed from a Helm chart in this repo, with health probes,
resource limits, and a hardened security context, and reachable at
`http://localhost:8000`.

**Out of scope for now:** a cloud cluster ([`infra/terraform/`](../../infra/terraform/)),
a container registry, an ingress or gateway, and Prometheus scraping. Each is
listed under [Later](#later).

## Decisions

| Decision | Choice | Why |
| --- | --- | --- |
| Local cluster | **kind** (not k3d) | kind runs standard upstream Kubernetes, the same as managed cloud clusters, so the chart carries over to a cloud cluster unchanged. It's the Kubernetes project's own testing tool and has an official GitHub Action for CI. k3d (k3s) starts faster and bundles a load balancer and ingress, but those are k3s-specific. |
| Packaging | **Helm 4** chart at `charts/inference-api/` | Matches the repo's planned `charts/` layout. Values files keep local and future cloud settings apart. |
| Getting the image into the cluster | `kind load docker-image` | No registry needed while everything runs locally. |
| Reaching the API | kind port mapping: host `8000` → NodePort `30080` | One service doesn't need an ingress. Many kind guides use ingress-nginx, which has been retired; revisit with the Gateway API when there's more than one service to route. |
| Versions | kind v0.33.0, node image `kindest/node:v1.37.0`, kubectl v1.37 (apt), Helm 4 (apt) | kind and the node image are pinned so the cluster is reproducible. kubectl stays within one minor version of the cluster. kubectl and Helm come from apt so they get updates with the rest of the system. |

## Layout

```
infra/kind/
  cluster.yaml                  # kind cluster config (node image, port mapping)
charts/inference-api/
  Chart.yaml
  values.yaml                   # defaults, cloud-friendly (ClusterIP service)
  values-kind.yaml              # local overrides (NodePort 30080, local image)
  templates/
    _helpers.tpl
    deployment.yaml
    service.yaml
    NOTES.txt
```

## Steps

Each step ends with a check that shows it's done.

### 1. Install the tools

Install kind, kubectl, and Helm, and raise the kernel's inotify limits for
kind; see [Install the tools](#install-the-tools).

**Done when:** `kind version`, `kubectl version --client`, `helm version`, and
the `sysctl` check print the values listed under [Check](#check).

### 2. Make the image Kubernetes-ready

The image runs as the user `app`, set by name (`USER app`). Kubernetes'
`runAsNonRoot` check needs a **numeric** user ID to prove the container isn't
root; with a name, the pod fails to start with "image has non-numeric user".

- In [`app/Dockerfile`](../../app/Dockerfile), create the user with a fixed ID
  (for example `useradd --uid 10001 ...`) and set `USER 10001`.
- Tag images with a version (for example `inference-api:0.1.0`), never only
  `:latest`. Kubernetes always tries to pull `:latest` from a registry, which
  fails for images loaded with `kind load`.

**Done when:** `docker run --rm inference-api:0.1.0 id -u` prints `10001`, and
the existing app CI still passes.

### 3. Create the cluster

Write `infra/kind/cluster.yaml` with:

- The cluster name, `infer-platform`, so `kind create` doesn't need `--name`.
- **1 control-plane node and 2 worker nodes.** Application pods run on the
  workers (the control plane is tainted against them), so the 2 replicas can
  land on separate nodes, and draining or losing a node can be tried out.
- The pinned node image, with its digest, on every node.
- A port mapping on the control-plane node from `127.0.0.1:8000` on the host to
  NodePort `30080`. A NodePort is open on every node, so traffic arriving at the
  control plane still reaches pods on the workers. Binding to `127.0.0.1` keeps
  the API off the local network.

```sh
kind create cluster --config infra/kind/cluster.yaml
```

kubectl's context becomes `kind-infer-platform`.

**Done when:** `kubectl get nodes` shows 3 `Ready` nodes: 1 `control-plane` and
2 workers.

### 4. Write the Helm chart

`charts/inference-api/` with:

- **Deployment**
  - 2 replicas, so restarts and rollouts can be seen without downtime, with a
    topology spread constraint so they run on different worker nodes. Use
    `whenUnsatisfiable: ScheduleAnyway` (a preference, not a rule), so both
    pods can still run on one worker while the other is drained.
  - Readiness and liveness probes on `GET /health`, port 8000.
  - Graceful shutdown: a 5-second `preStop` sleep and a 30-second termination
    grace period. Kubernetes removes a stopping pod from the Service and
    signals it at the same time, and the removal takes a moment to reach
    every node; without the sleep, step 6 measured 3 of 181 requests failing
    during a rolling update. With it, every rollout, drain, and pod deletion
    ran with no failed requests.
  - Resources: requests `cpu: 100m`, `memory: 128Mi`; limit `memory: 256Mi`.
    No CPU limit, so the API isn't throttled while the node has spare CPU.
  - Security context: `runAsNonRoot: true`, `runAsUser: 10001`,
    `runAsGroup: 10001`, `allowPrivilegeEscalation: false`, all capabilities
    dropped, `readOnlyRootFilesystem: true`, `seccompProfile: RuntimeDefault`.
    Step 2 confirmed the API runs read-only with no capabilities, so no
    writable `emptyDir` is needed. Together these meet Kubernetes' strictest
    built-in Pod Security level, "restricted".
  - `automountServiceAccountToken: false`: the API never calls the
    Kubernetes API, so its pods get no credentials for it.
  - `APP_NAME` and `APP_VERSION` set from chart values.
  - `imagePullPolicy: IfNotPresent`.
- **Service:** `ClusterIP` by default; `values-kind.yaml` switches it to
  `NodePort` `30080` to line up with the kind port mapping.

**Done when:** `helm lint charts/inference-api` passes, and
`helm template charts/inference-api -f charts/inference-api/values-kind.yaml`
renders the expected Deployment and Service.

### 5. Build, load, and install

```sh
docker build -t inference-api:0.1.0 app/
kind load docker-image inference-api:0.1.0 --name infer-platform
helm upgrade --install inference-api charts/inference-api \
  -f charts/inference-api/values-kind.yaml --wait
```

**Done when:** `helm status inference-api` reports `deployed`, and
`kubectl get pods` shows 2 pods `Running` and ready.

### 6. Verify

- `curl localhost:8000/health` returns `{"status":"ok"}`.
- `POST /predict` echoes the prompt, and `/metrics` returns Prometheus metrics.
- `kubectl get pods -o wide` shows the 2 pods on different worker nodes.
- Drain one worker (`kubectl drain <node> --ignore-daemonsets`); its pod moves
  to the other worker and the API keeps answering. Bring it back with
  `kubectl uncordon <node>`.
- Delete one pod (`kubectl delete pod <name>`); a replacement starts and the API
  keeps answering throughout.
- Change a value (for example `APP_VERSION`), run `helm upgrade` again, and
  watch a rolling update with no failed requests.
- Undo it with `helm rollback inference-api`.

Stop anything else using host port 8000 first, such as a `docker run` of the
image, or the kind cluster can't be created.

**Done when:** all of the above behave as described.

### 7. Add CI for the chart

A `charts` workflow, following the repo's
[one-workflow-per-component convention](../../README.md#repository-conventions):

- **`lint` job:** `helm lint --strict` and render the templates, with the
  default values and with `values-kind.yaml`.
- **`deploy` job:** create the same 3-node cluster from
  `infra/kind/cluster.yaml` with `helm/kind-action`, build and load the image,
  and install the chart into a namespace that *enforces* the "restricted" Pod
  Security level, so a security regression fails the install. Then check:
  - `/health`, `/predict`, and `/metrics` through the port mapping;
  - the 2 replicas run on different workers;
  - a rolling upgrade and a `helm rollback` each complete with no failed
    requests, measured by [`charts/scripts/probe.sh`](../scripts/probe.sh)
    (the step 6 probe, kept in the repo), and serve the expected version.
- Paths filter: `charts/**`, `app/**`, and `infra/kind/**` (ignoring
  Markdown), because a change to the app or the cluster config can break the
  deployment too.

**Done when:** the workflow passes on GitHub, and a change to only another
component doesn't trigger it.

### 8. Document

- `charts/README.md`: how to create the cluster, install, upgrade, and tear
  down (`kind delete cluster --name infer-platform`).
- Root README: mark the chart as working and update the components table.

## Later

- **Prometheus:** install the Prometheus stack in the cluster and add a
  `ServiceMonitor` for the API, so `/metrics` is actually scraped. Then the
  dotted Prometheus line in the architecture diagram becomes solid. Done:
  see the [monitoring plan](../../infra/monitoring/docs/monitoring-plan.md).
- **Cloud cluster:** the same chart with a cloud values file, once
  `infra/terraform/` exists and a provider is chosen.
- **Registry:** push images to a registry instead of `kind load`.
- **Routing:** a Gateway API controller once there's more than one service.
- **Autoscaling:** a `HorizontalPodAutoscaler`, once `/predict` does real work.

## Install the tools

For Ubuntu on x86-64. kubectl and Helm come from apt repositories; kind comes
from its release binary, because Ubuntu's own `kind` package is several
versions behind. kind uses the existing Docker installation.

### kubectl (apt, official Kubernetes repository)

The repository is per Kubernetes minor version (`v1.37` in the URLs). `apt
upgrade` brings patch releases; moving to a new minor version means changing
the URLs.

```sh
sudo apt-get update
sudo apt-get install -y apt-transport-https ca-certificates curl gnupg
curl -fsSL https://pkgs.k8s.io/core:/stable:/v1.37/deb/Release.key \
  | sudo gpg --dearmor -o /etc/apt/keyrings/kubernetes-apt-keyring.gpg
sudo chmod 644 /etc/apt/keyrings/kubernetes-apt-keyring.gpg
echo 'deb [signed-by=/etc/apt/keyrings/kubernetes-apt-keyring.gpg] https://pkgs.k8s.io/core:/stable:/v1.37/deb/ /' \
  | sudo tee /etc/apt/sources.list.d/kubernetes.list
sudo chmod 644 /etc/apt/sources.list.d/kubernetes.list
sudo apt-get update
sudo apt-get install -y kubectl
```

### Helm (apt, community repository)

Maintained by the Helm community and hosted by Buildkite, not by the Helm
project itself. It serves Helm 4 and can trail the latest release slightly.
The repository's signing key fingerprint is
`DDF78C3E6EBB2D2CC223C95C62BA89D07698DBC6`, as listed on Helm's install page.

```sh
sudo apt-get install -y curl gpg
curl -fsSL https://packages.buildkite.com/helm-linux/helm-debian/gpgkey \
  | sudo tee /etc/apt/keyrings/helm.asc >/dev/null
sudo tee /etc/apt/sources.list.d/helm-stable-debian.sources >/dev/null <<'SOURCES'
Types: deb
URIs: https://packages.buildkite.com/helm-linux/helm-debian/any/
Suites: any
Components: main
Signed-By: /etc/apt/keyrings/helm.asc
SOURCES
sudo apt-get update
sudo apt-get install -y helm
```

### kind (release binary)

Checked against its published SHA-256 checksum and installed to
`~/.local/bin`, which is on `PATH`, so no `sudo` is needed. The
`sha256sum -c` line must print `OK`; if it doesn't, don't install it.

```sh
KIND_VERSION=v0.33.0
cd "$(mktemp -d)"
curl -fLO "https://github.com/kubernetes-sigs/kind/releases/download/${KIND_VERSION}/kind-linux-amd64"
curl -fLO "https://github.com/kubernetes-sigs/kind/releases/download/${KIND_VERSION}/kind-linux-amd64.sha256sum"
sha256sum -c kind-linux-amd64.sha256sum
install -m 0755 kind-linux-amd64 ~/.local/bin/kind
cd - >/dev/null
```

### Raise inotify limits

Kubernetes components inside a kind node, such as the kubelet and the container
runtime, watch many files with the kernel's inotify feature. Ubuntu's defaults
(65,536 watches and 128 instances per user) are too low for that, and running
out shows up as confusing pod errors such as "too many open files". Processes in
kind's node containers run as root, so they count against root's limits on the
host. These are the values kind recommends in its
[known issues](https://kind.sigs.k8s.io/docs/user/known-issues/); this makes
them permanent and applies them right away:

```sh
sudo tee /etc/sysctl.d/99-kind-inotify.conf >/dev/null <<'SYSCTL'
# Recommended by kind (https://kind.sigs.k8s.io/docs/user/known-issues/)
fs.inotify.max_user_watches = 524288
fs.inotify.max_user_instances = 512
SYSCTL
sudo sysctl --system
```

### Check

```sh
kind version              # v0.33.0
kubectl version --client  # v1.37.x
helm version              # v4.x
sysctl fs.inotify.max_user_watches fs.inotify.max_user_instances  # 524288, 512
```
