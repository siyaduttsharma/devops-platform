# Contributing

## Repository layout

```
.
├── docs/                 # ADRs and SRE runbooks
├── terraform/
│   ├── bootstrap/        # one-off: S3 state bucket + DynamoDB lock table
│   ├── modules/          # reusable, versioned modules (vpc, eks, iam, rds)
│   └── envs/             # thin per-environment root modules
├── services/
│   └── control-plane/    # FastAPI platform control-plane API
├── deploy/
│   ├── helm/             # Helm charts
│   └── argocd/           # Argo CD projects and applications
├── observability/        # Prometheus rules, ServiceMonitors, Grafana dashboards
└── .github/workflows/    # CI/CD pipelines
```

## Workflow

1. Run `make bootstrap` once to install hooks.
2. Branch from `main`: `feat/<topic>`, `fix/<topic>`, `chore/<topic>`.
3. Use [Conventional Commits](https://www.conventionalcommits.org/) - enforced
   by a `commit-msg` hook.
4. Open a PR. CI must be green; Terraform changes show a plan comment.
5. Significant design changes need an ADR in `docs/adr/`.

## Terraform conventions

- Modules expose only what callers need; every variable and output is documented.
- No provider blocks inside modules - providers are configured in env roots.
- Tag every resource via provider `default_tags`.
