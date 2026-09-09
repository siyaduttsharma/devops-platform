# Argo CD

```
deploy/argocd/
├── projects/platform.yaml        # AppProject: allowed repos, destinations, RBAC, sync windows
├── bootstrap/root-<env>.yaml     # app-of-apps root, applied once per cluster
└── apps/<env>/                   # child Applications reconciled by the root
    ├── platform-baseline.yaml    # wave -10: namespace, default-deny, ExternalSecret
    ├── cert-manager-issuers.yaml # wave  -5: ClusterIssuers
    ├── observability.yaml        # wave  -5: PrometheusRules, AlertmanagerConfig, dashboards
    └── control-plane.yaml        # wave   0: Helm release (Rollout in staging/prod)
```

## Release flow

1. CI builds and pushes `ghcr.io/siyaduttsharma/platform-control-plane:<sha>`.
2. CI (or the control-plane API) commits the new tag to
   `deploy/helm/control-plane/values-<env>.yaml`.
3. Argo CD detects the change and syncs; in staging/prod Argo Rollouts runs
   the canary and Prometheus analysis.
4. Roll back with `git revert` or `kubectl argo rollouts abort control-plane -n platform`.
