# Incident response process

This is the process for any incident affecting the internal platform
(control plane, EKS clusters, CI/CD, or shared data stores).

## Severity levels

| Sev  | Definition                                                                 | Response            | Comms cadence |
|------|----------------------------------------------------------------------------|---------------------|---------------|
| SEV1 | Prod deployments blocked for all teams, or a platform failure causing customer-facing outage | Page on-call + IC immediately, 24/7 | Every 30 min |
| SEV2 | Major degradation (error budget burning critically, one environment down, canaries failing for many teams) | Page on-call, 24/7 | Every 60 min |
| SEV3 | Minor/partial degradation with workaround; staging/dev only               | Business hours      | Daily         |

When in doubt, declare the higher severity; downgrading is cheap.

## Roles

- **Incident Commander (IC)** - owns the incident, makes decisions, delegates. Does not debug.
- **Operations lead** - investigates and applies mitigations. May be the on-call engineer.
- **Comms lead** - posts updates to `#incidents` and the status page; shields the operators.
- **Scribe** - keeps the timeline in the incident doc (can be the comms lead for SEV2/3).

For SEV3 one person may hold all roles.

## Lifecycle

1. **Detect** - an alert fires (PagerDuty) or someone reports a problem in `#platform-help`.
2. **Declare** - run `/incident declare sev<N> <summary>` in Slack. This creates
   `#inc-YYYYMMDD-<slug>`, a Zoom bridge and the incident doc from the template.
3. **Triage** - IC confirms severity and impact (which environments, which teams, since when).
   Check the [control-plane dashboard](https://grafana.platform.example.internal/d/control-plane-overview)
   and Argo CD for recent syncs - most incidents follow a change.
4. **Mitigate first, root-cause later.** Preferred mitigations, in order:
   1. Abort or roll back the most recent rollout:
      `kubectl argo rollouts abort control-plane -n platform` or `git revert` the GitOps commit.
   2. Scale out: raise HPA `maxReplicas` in the values file (or `kubectl scale` as a stop-gap
      and record it - Argo CD self-heal will revert manual changes).
   3. Fail over / disable a dependency (e.g. switch `CP_DEPLOYER=dry-run` to stop write traffic to GitHub).
5. **Communicate** - post an update at the cadence above even if nothing changed:
   *impact, current hypothesis, next action, next update time*.
6. **Resolve** - impact has ended and metrics have been normal for 15 minutes.
   IC announces resolution in `#incidents`.
7. **Follow up** - SEV1/SEV2 require a blameless postmortem within 5 business days
   ([template](postmortem-template.md)). Action items get tickets with owners and due dates.

## Change freeze during incidents

While a SEV1/SEV2 is open, only changes approved by the IC may be merged to
`main`. Argo CD prod sync windows allow manual syncs so mitigations are never blocked.

## Useful commands

```bash
# Who/what changed recently?
argocd app history control-plane-prod
git log --since="3 hours ago" --oneline -- deploy/ terraform/

# Rollout state and abort
kubectl argo rollouts get rollout control-plane -n platform --watch
kubectl argo rollouts abort control-plane -n platform

# Pod health and recent events
kubectl -n platform get pods -l app.kubernetes.io/name=control-plane -o wide
kubectl -n platform get events --sort-by=.lastTimestamp | tail -30

# Logs for one request (structured JSON)
kubectl -n platform logs -l app.kubernetes.io/name=control-plane --since=30m \
  | jq -c 'select(.request_id == "<id>")'
```
