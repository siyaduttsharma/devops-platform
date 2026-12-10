# 0004. GitOps delivery with Argo CD and Argo Rollouts

- **Status:** Accepted
- **Date:** 2026-12-10
- **Deciders:** platform-team

## Context

Push-based deploys from CI require cluster-admin credentials in CI and make
drift invisible. We also need progressive delivery to limit the blast
radius of bad releases.

## Decision

- Argo CD reconciles cluster state from `deploy/` in this repository
  (app-of-apps pattern, one `Application` per service per environment).
- CI never talks to the Kubernetes API; it only builds images and commits an
  image tag bump.
- Argo Rollouts performs canary releases gated on Prometheus analysis
  (success rate and p99 latency).

## Consequences

- Git history is the audit log of every production change.
- Rollback is `git revert` or an Argo Rollouts abort.
- Requires running and upgrading Argo CD and Rollouts controllers.
