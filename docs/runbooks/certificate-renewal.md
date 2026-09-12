# Certificate not renewing

**Alerts:** `CertificateExpiringSoon` (< 14 days), `CertificateNotReady`

cert-manager renews 30 days before expiry, so the 14-day alert means renewal
has been failing for over two weeks.

## Diagnose

```bash
kubectl get certificate -A
kubectl -n platform describe certificate control-plane-tls
kubectl -n platform get certificaterequest,order,challenge
kubectl -n cert-manager logs deploy/cert-manager --since=1h | grep -i error
```

| Problem | Fix |
|---------|-----|
| Challenge stuck, Route 53 `AccessDenied` | cert-manager IRSA role lost `route53:ChangeResourceRecordSets` on the hosted zone |
| ACME `rateLimited` | Too many failed orders; wait for the window, use `letsencrypt-staging` while debugging |
| Issuer not ready | `kubectl describe clusterissuer letsencrypt-prod`; account key secret missing |

## Mitigate

After fixing the cause, force a re-issue:

```bash
kubectl cert-manager renew -n platform control-plane-tls
```
