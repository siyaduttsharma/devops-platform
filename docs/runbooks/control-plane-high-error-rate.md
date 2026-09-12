# Control plane: high error rate / error budget burn

**Alerts:** `ControlPlaneErrorBudgetBurnCritical` (page), `ControlPlaneErrorBudgetBurnSlow` (ticket)
**SLO:** 99.9% of requests non-5xx over 30 days.

## Impact

Teams cannot register services or trigger deployments; ChatOps and CI
release jobs calling the API fail. Running workloads are **not** affected.

## Diagnose

1. Open the [dashboard](https://grafana.platform.example.internal/d/control-plane-overview).
   - Is the error ratio concentrated on one route? (`Request rate by route`, `Error ratio`)
   - Is it only the canary? (`Stable vs canary error ratio`) - if so, Argo Rollouts
     analysis should abort on its own; confirm with
     `kubectl argo rollouts get rollout control-plane -n platform`.
2. Did something change? `argocd app history control-plane-<env>` and recent commits
   under `deploy/` and `services/control-plane/`.
3. Read the errors (logs are JSON):
   ```bash
   kubectl -n platform logs -l app.kubernetes.io/name=control-plane --since=15m \
     | jq -c 'select(.level == "ERROR") | {timestamp, message, http_path, exception}' | head -50
   ```
4. Check readiness: `kubectl -n platform get pods -l app.kubernetes.io/name=control-plane`.
   Pods flapping `0/1` point at a failing dependency - `curl` `/readyz` from a debug pod
   to see which check fails.

## Mitigate

| Cause | Action |
|-------|--------|
| Bad release | `kubectl argo rollouts abort control-plane -n platform`, then `git revert` the tag bump |
| Dependency (DB / Secrets Manager) failing | See [database-degraded](database-degraded.md); 5xx on reads should stop once readiness removes bad pods |
| GitHub API errors on deployments | These surface as failed deployments, not 5xx - see [deployment-failures](deployment-failures.md) |
| Overload | Raise `autoscaling.maxReplicas` in `values-<env>.yaml`; see [high latency](control-plane-high-latency.md) |

## Escalate

If not mitigated within 30 minutes, declare SEV2 per the
[incident process](incident-response.md) and page the platform secondary.
