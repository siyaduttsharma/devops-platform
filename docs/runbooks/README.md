# Runbooks

Every alert's `runbook_url` points here. Runbooks are written for a tired
on-call engineer at 3am: symptoms, impact, diagnosis steps, mitigations,
escalation.

- [Incident response process](incident-response.md)
- [Postmortem template](postmortem-template.md)

| Alert(s)                                                         | Runbook |
|------------------------------------------------------------------|---------|
| ControlPlaneErrorBudgetBurnCritical / Slow                       | [control-plane-high-error-rate](control-plane-high-error-rate.md) |
| ControlPlaneHighLatency, PlatformHPAMaxedOut                     | [control-plane-high-latency](control-plane-high-latency.md) |
| ControlPlaneDown                                                 | [control-plane-down](control-plane-down.md) |
| ControlPlaneDeploymentFailures, ArgoCDApp*, CanaryRolloutAborted | [deployment-failures](deployment-failures.md) |
| PlatformPodCrashLooping, PlatformPDBAtLimit                      | [pod-crashloop](pod-crashloop.md) |
| CertificateExpiringSoon, CertificateNotReady                     | [certificate-renewal](certificate-renewal.md) |
| RDSHighCPU, RDSLowFreeStorage, RDSConnectionsHigh                | [database-degraded](database-degraded.md) |
