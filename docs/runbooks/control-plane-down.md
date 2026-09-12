# Control plane: down / no scrape targets

**Alert:** `ControlPlaneDown` (no successful scrape for 3 minutes) - **page**

## Is it really down?

```bash
kubectl -n platform get pods,svc,endpoints -l app.kubernetes.io/name=control-plane
curl -sf https://control-plane.<env>.platform.example.internal/healthz
```

- Pods running and `/healthz` OK -> it is a **monitoring** problem: check the
  ServiceMonitor labels (`release: kube-prometheus-stack`), Prometheus targets page,
  and the NetworkPolicy rule allowing the `monitoring` namespace.
- No pods / all pods failing -> continue.

## Diagnose

1. `kubectl -n platform describe pods -l app.kubernetes.io/name=control-plane` - look for
   `ImagePullBackOff` (bad tag or GHCR auth), `CrashLoopBackOff` (see
   [pod-crashloop](pod-crashloop.md)), or `Pending` (no capacity / taints).
2. Argo CD: `argocd app get control-plane-<env>` - was the Deployment/Rollout deleted or
   is the app stuck syncing?
3. Cluster-level: `kubectl get nodes`; check the EKS console for control-plane health.

## Mitigate

- Bad image tag: revert the GitOps commit that set it; Argo CD redeploys the previous tag.
- Pending pods: check managed node group scaling limits in Terraform (`node_groups.max_size`).
- Whole cluster unavailable: declare SEV1 per the [incident process](incident-response.md).
