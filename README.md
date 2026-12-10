# Internal DevOps & Cloud Platform

A production-style internal developer platform on AWS: infrastructure as code,
an EKS runtime, a self-service control-plane API, GitOps delivery with
analysis-gated canary releases, and SLO-based observability with runbooks.

## Architecture

```mermaid
flowchart LR
    subgraph Dev["Developers & automation"]
        eng["Engineer / ChatOps"]
        gh["GitHub repo<br/>(this repository)"]
    end

    subgraph CI["GitHub Actions"]
        ci["lint · test · Trivy<br/>build · sign · push"]
        tf["terraform plan / apply"]
        rel["release: promote tag<br/>dev → staging → prod"]
    end

    ghcr[("GHCR<br/>signed images")]

    subgraph AWS["AWS account per environment"]
        oidc["IAM OIDC roles<br/>(plan read-only / apply gated)"]
        s3[("S3 state + DynamoDB lock")]

        subgraph VPC["VPC (3 AZs)"]
            subgraph Public["public subnets"]
                nlb["NLB / ingress-nginx"]
                nat["NAT gateways"]
            end
            subgraph Private["private subnets · EKS"]
                argocd["Argo CD"]
                rollouts["Argo Rollouts"]
                cp["control-plane API<br/>(FastAPI, IRSA)"]
                prom["Prometheus · Alertmanager · Grafana"]
            end
            subgraph Data["database subnets"]
                rds[("RDS PostgreSQL<br/>Multi-AZ, KMS")]
            end
        end
        sm["Secrets Manager"]
    end

    pd["PagerDuty / Slack"]

    eng -->|PR| gh
    eng -->|"POST /deployments"| nlb --> cp
    gh --> ci --> ghcr
    gh --> tf -->|OIDC| oidc --> s3
    ci -->|image built on main| rel -->|commit image.tag| gh
    cp -->|"commit image.tag (GitHub API)"| gh
    argocd -->|pull & reconcile| gh
    argocd --> rollouts -->|canary weights| nlb
    rollouts -->|analysis queries| prom
    cp --> rds
    cp -->|IRSA| sm
    prom -->|scrape| cp
    prom --> pd
    ghcr -->|pull| Private
```

### Delivery flow

```mermaid
sequenceDiagram
    autonumber
    participant Dev as Engineer
    participant GH as GitHub
    participant CI as Actions
    participant Argo as Argo CD
    participant AR as Argo Rollouts
    participant P as Prometheus

    Dev->>GH: merge PR to main
    GH->>CI: control-plane / image
    CI->>CI: test in Docker, Trivy gate, push + cosign
    CI->>GH: release: commit tag to values-dev.yaml
    Argo->>GH: detect change, sync
    CI->>Argo: wait for Healthy
    CI->>GH: commit tag to values-staging.yaml
    Argo->>AR: Rollout spec changed
    loop each canary step (10% → 25% → 50%)
        AR->>P: success rate ≥ 99%, p99 ≤ 500ms?
        P-->>AR: pass / fail
    end
    AR-->>Argo: Healthy (or abort → Degraded, promotion stops)
    CI->>GH: prod (after environment approval)
```

## Repository layout

| Path | What it is |
|------|------------|
| [`terraform/bootstrap`](terraform/bootstrap) | One-off S3 + DynamoDB + KMS remote-state backend per account |
| [`terraform/modules/vpc`](terraform/modules/vpc) | 3-tier VPC, per-AZ NAT, flow logs, VPC endpoints |
| [`terraform/modules/eks`](terraform/modules/eks) | EKS with KMS secrets encryption, access entries, IMDSv2 node groups, add-ons, IRSA |
| [`terraform/modules/iam`](terraform/modules/iam) | Least-privilege IRSA role factory, GitHub OIDC plan/apply roles |
| [`terraform/modules/rds`](terraform/modules/rds) | Hardened PostgreSQL with managed secrets, forced TLS, Performance Insights |
| [`terraform/envs`](terraform/envs) | dev / staging / prod roots (identical code, different `tfvars`) |
| [`services/control-plane`](services/control-plane) | FastAPI service catalog + deployment trigger API |
| [`deploy/helm/control-plane`](deploy/helm/control-plane) | Helm chart: Deployment/Rollout, HPA, PDB, NetworkPolicy, Ingress/TLS, ServiceMonitor |
| [`deploy/k8s`](deploy/k8s) | Namespace baseline (PSS restricted, default-deny), ExternalSecret, ClusterIssuers |
| [`deploy/argocd`](deploy/argocd) | AppProject, app-of-apps roots and per-env Applications |
| [`observability`](observability) | SLO recording rules and alerts, platform alerts, Alertmanager routing, Grafana dashboard |
| [`docs/adr`](docs/adr) | Architecture decision records |
| [`docs/runbooks`](docs/runbooks) | Incident process and a runbook for every alert |
| [`.github/workflows`](.github/workflows) | CI/CD pipelines |

## Environments

| | dev | staging | prod |
|---|---|---|---|
| VPC | 10.10.0.0/16, 2 AZs | 10.20.0.0/16, 3 AZs | 10.30.0.0/16, 3 AZs |
| NAT | single | single | one per AZ |
| EKS API | public (VPN CIDR only) | private | private |
| Nodes | 2-5 spot t3.large | 3-8 spot m6i.large | system 3-6 + general 3-20 on-demand |
| RDS | t4g.medium, single-AZ, 3d backups | r6g.large, Multi-AZ, 7d | r6g.xlarge, Multi-AZ, 35d |
| Release strategy | rolling, dry-run deployer | canary 10/25/50/100 | canary 5/20/50/100 + approval |

## CI/CD pipelines

| Workflow | Trigger | Does |
|----------|---------|------|
| `control-plane / ci` | PR, main | ruff lint/format, pytest on 3.12 + 3.13, 85% coverage floor |
| `control-plane / image` | PR, main | tests in Docker, Trivy gate on HIGH/CRITICAL, SARIF, SBOM + provenance, cosign sign, push to GHCR |
| `security` | PR, main, nightly | Trivy IaC config, dependency and secret scans; gitleaks over full history |
| `terraform` | PR, main | fmt, validate, tflint, env drift check; per-env plan comment via OIDC; sequential gated apply |
| `kubernetes / validate` | PR, main | `helm lint --strict` + kubeconform of rendered chart and raw manifests, CRDs included |
| `release` | image built on main | promotes the tag dev → staging → prod, waiting on Argo CD health (canary analysis) |

No long-lived cloud credentials exist in CI: AWS access is GitHub OIDC only,
and the apply role trusts only jobs bound to a protected GitHub environment.

## Control-plane API

```bash
# register a service
curl -X POST https://control-plane.platform.example.internal/api/v1/services \
  -H "Authorization: Bearer $TOKEN" -H 'content-type: application/json' \
  -d '{"name":"checkout-api","team":"payments","tier":"critical",
       "repository":"https://github.com/example/checkout-api"}'

# trigger a canary deployment to prod
curl -X POST https://control-plane.platform.example.internal/api/v1/services/checkout-api/deployments \
  -H "Authorization: Bearer $TOKEN" -H 'content-type: application/json' \
  -d '{"environment":"prod","image_tag":"sha-3f9c2a1","reason":"bump payment SDK"}'
```

Change policy is enforced in the API: critical/high-tier services must use
the canary strategy in prod, and only one active deployment may exist per
service and environment. See the [service README](services/control-plane/README.md)
for every endpoint and setting.

## Observability & SRE

- **SLO:** 99.9% non-5xx over 30 days, with multi-window multi-burn-rate
  alerts (14.4x/6x page, 3x/1x ticket).
- **Dashboard:** *Control Plane / Overview* - SLO stats, RED metrics, stable vs
  canary error ratio, deployment outcomes, saturation.
- **Alerting:** critical → PagerDuty + Slack, warning → Slack; every alert links
  a runbook in [`docs/runbooks`](docs/runbooks).
- **Logs:** single-line JSON with `request_id`, correlated via `X-Request-ID`.

## Getting started

```bash
make bootstrap                 # pre-commit hooks + Python dev deps
make lint                      # all linters
make test                      # control-plane unit tests
make run                       # API on http://localhost:8080/docs (CP_AUTH_ENABLED=false for local)

# infrastructure (needs AWS credentials for the target account)
cd terraform/bootstrap && terraform apply -var environment=dev
make tf-plan ENV=dev

# render manifests
make helm-template ENV=staging
```

## Security posture

- Encryption at rest with customer-managed KMS keys (state, EKS secrets, RDS, Performance Insights).
- IMDSv2 with hop limit 1; pods get AWS access only through IRSA, and NetworkPolicy blocks instance metadata.
- Pod Security Standard `restricted`, non-root read-only containers, all capabilities dropped.
- Default-deny NetworkPolicies; RDS reachable only from the cluster security group.
- Signed images with SBOM/provenance; Trivy gates on fixable HIGH/CRITICAL CVEs.

## Decisions

See [`docs/adr`](docs/adr) - Terraform layout and state, EKS, GitOps with Argo CD/Rollouts, and the FastAPI control plane.
