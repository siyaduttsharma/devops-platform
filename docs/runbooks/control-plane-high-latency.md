# Control plane: high latency / autoscaler saturated

**Alerts:** `ControlPlaneHighLatency` (p99 > 500ms for 10m), `PlatformHPAMaxedOut`

## Diagnose

1. Dashboard -> `Latency percentiles` and `Request rate by route`. A traffic spike on
   one route (often a CI job polling `GET /deployments/{id}` in a tight loop) is the
   most common cause.
2. Saturation row:
   - CPU near or above request on all pods and HPA at max -> capacity problem.
   - CPU low but latency high -> waiting on a dependency (DB, GitHub, STS).
3. Throttling: `rate(container_cpu_cfs_throttled_periods_total{namespace="platform"}[5m])`.
   We deliberately set no CPU limit; throttling here means someone added one.
4. Node pressure: `kubectl top nodes`, and `kubectl describe node <node>` for pressure conditions.

## Mitigate

- **Capacity:** raise `autoscaling.maxReplicas` in `deploy/helm/control-plane/values-<env>.yaml`
  and merge; Argo CD applies it within ~3 minutes. Emergency only:
  `kubectl -n platform patch hpa control-plane -p '{"spec":{"maxReplicas":20}}'`
  (self-heal will revert it - follow up with the Git change).
- **Abusive client:** identify by `user_agent` / `client_ip` in access logs and lower
  `ingress.rateLimitRps`, or contact the owning team.
- **Slow dependency:** see [database-degraded](database-degraded.md).

## Escalate

Latency combined with errors burning budget -> follow
[high error rate](control-plane-high-error-rate.md).
