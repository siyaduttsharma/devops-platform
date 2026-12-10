# 0003. Amazon EKS as the workload runtime

- **Status:** Accepted
- **Date:** 2026-12-10
- **Deciders:** platform-team

## Context

Product teams currently deploy to a mix of EC2 Auto Scaling Groups and ECS.
We want a single runtime with a consistent deployment, scaling and
observability story.

## Decision

Standardise on Amazon EKS with managed node groups, private API endpoint
(public endpoint restricted to the corporate CIDR during migration), IRSA for
pod-level IAM, and the VPC CNI with network policy enforcement enabled.

## Consequences

- Kubernetes skills become a prerequisite for product teams; mitigated by
  a paved-road Helm chart and the control-plane API.
- Cluster upgrades become a platform-team responsibility (quarterly cadence).
- Pod-level IAM via IRSA removes node-wide instance-profile privileges.
