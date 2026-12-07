# infra/terraform

Infrastructure as code for running the platform in the cloud.

> **Status:** planned. Nothing is implemented yet, and the cloud provider
> hasn't been chosen.

## Planned scope

- A Kubernetes cluster for the services deployed with the [Helm charts](../../charts/).
- A container registry for the service images.
- Networking, access, and any managed services the platform needs, such as
  model hosting or a managed Prometheus.

## Conventions

- Remote state with locking, never local state files committed to the repo.
- Separate configurations per environment (for example `dev`, `prod`) sharing
  modules.
- CI runs `terraform fmt -check` and `terraform validate`, and posts
  `terraform plan` on pull requests, in a workflow filtered to `infra/**`.

## Open questions

- Which cloud provider to use.
- Whether to deploy only a dev environment, or production as well.
