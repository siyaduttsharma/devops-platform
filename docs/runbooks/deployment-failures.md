# Deployment failures, Argo CD drift and aborted canaries

**Alerts:** `ControlPlaneDeploymentFailures`, `ArgoCDAppDegraded`, `ArgoCDAppOutOfSync`, `CanaryRolloutAborted`

## How a deployment flows

`POST /deployments` -> worker commits `image.tag` to `values-<env>.yaml` -> Argo CD sync
-> Argo Rollouts canary with Prometheus analysis -> Healthy.
A failure can happen at each hop; find which one first.

## 1. Control-plane deployment status = failed

```bash
curl -s https://control-plane.<env>.platform.example.internal/api/v1/deployments/<id> | jq .message
```

| Message | Fix |
|---------|-----|
| `GitOps values file not found` | Service has no `deploy/helm/<service>/values-<env>.yaml`; onboard it |
| `401` / `403` from GitHub | `CP_GITHUB_TOKEN` expired or lacks `contents:write`; rotate in Secrets Manager `platform/control-plane`, ExternalSecret refreshes within 1h (or `kubectl annotate externalsecret control-plane-secrets force-sync=$(date +%s) -n platform`) |
| `concurrent change to values file` | Retry; another commit raced this one |

## 2. Argo CD OutOfSync / Degraded

```bash
argocd app get control-plane-<env> --show-operation
argocd app diff control-plane-<env>
```

- **Sync failed** (invalid manifest, webhook rejection): fix in Git; never edit live objects.
- **OutOfSync with no Git change**: someone edited the cluster by hand. Self-heal reverts it;
  find out who via CloudTrail/EKS audit logs before they do it again.
- **Degraded**: usually the Rollout was aborted - see 3.

## 3. Canary aborted

```bash
kubectl argo rollouts get rollout control-plane -n platform
kubectl -n platform get analysisrun --sort-by=.metadata.creationTimestamp | tail -3
kubectl -n platform describe analysisrun <name>   # which metric failed, measured values
```

The abort already returned 100% of traffic to stable - **user impact is over**. Then:

1. Compare canary vs stable on the dashboard (`Stable vs canary error ratio`).
2. Fix forward with a new tag, or revert the tag bump so Git matches what is running.
3. If the analysis was a false positive (e.g. no traffic and a query edge case), fix the
   `AnalysisTemplate` and `kubectl argo rollouts retry rollout control-plane -n platform`.
