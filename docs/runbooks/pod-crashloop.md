# Pods crash looping / PDB at limit

**Alerts:** `PlatformPodCrashLooping`, `PlatformPDBAtLimit`

## Diagnose

```bash
kubectl -n platform get pods -o wide
kubectl -n platform describe pod <pod>              # Last State, Reason, Exit Code, events
kubectl -n platform logs <pod> --previous | tail -50
```

| Symptom | Likely cause |
|---------|--------------|
| `OOMKilled` (exit 137) | Memory limit too low or a leak - compare with dashboard memory panel |
| Exit 1 immediately, `ValidationError` for `CP_*` in logs | Bad config in ConfigMap/Secret (e.g. malformed `CP_API_TOKEN_HASHES` JSON) |
| `RuntimeError: CP_GITHUB_TOKEN is required` | `deployer: github` but the ExternalSecret did not sync |
| Liveness probe failures in events | Event loop blocked; check CPU and recent code changes |
| `Read-only file system` | Code writing outside `/tmp`; only `/tmp` is writable |

## Mitigate

- Config error: fix in Git (values file or Secrets Manager) - pods recover on next restart.
- OOM: raise `resources.limits.memory` in the values file; investigate the leak afterwards.
- Release-related: abort/revert per [deployment-failures](deployment-failures.md).

A PDB at its limit blocks node drains. If an EKS upgrade is in progress and
the pods are healthy-but-slow, pause the upgrade rather than deleting the PDB.
