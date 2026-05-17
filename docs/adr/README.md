# Architecture Decision Records

We record significant architectural decisions using the lightweight
[Michael Nygard format](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions).

| #    | Title                                             | Status   |
|------|---------------------------------------------------|----------|
| 0001 | [Record architecture decisions](0001-record-architecture-decisions.md) | Accepted |
| 0002 | [Terraform with remote S3 state and per-env roots](0002-terraform-state-and-environments.md) | Accepted |
| 0003 | [Amazon EKS as the workload runtime](0003-eks-as-runtime.md) | Accepted |
| 0004 | [GitOps delivery with Argo CD and Argo Rollouts](0004-gitops-with-argocd.md) | Accepted |
| 0005 | [Python/FastAPI for the platform control plane](0005-control-plane-fastapi.md) | Accepted |

## Process

1. Copy `template.md` to `NNNN-short-title.md`.
2. Open a PR; status starts as **Proposed**.
3. On merge, flip status to **Accepted**. Superseded ADRs are never deleted -
   mark them **Superseded by NNNN**.
