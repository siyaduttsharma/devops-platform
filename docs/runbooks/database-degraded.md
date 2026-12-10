# RDS PostgreSQL degraded

**Alerts:** `RDSHighCPU`, `RDSLowFreeStorage` (page), `RDSConnectionsHigh`

Instance: `platform-<env>-control-plane` (Terraform module `terraform/modules/rds`).
Credentials: RDS-managed secret in Secrets Manager (see `terraform output database_secret_arn`).

## Diagnose

1. **Performance Insights** (RDS console) -> top SQL by load and wait events.
2. Slow statements are logged (`log_min_duration_statement = 500ms`):
   CloudWatch Logs `/aws/rds/instance/platform-<env>-control-plane/postgresql`.
3. Connections by client:
   ```sql
   SELECT usename, application_name, client_addr, state, count(*)
   FROM pg_stat_activity GROUP BY 1,2,3,4 ORDER BY 5 DESC;
   ```
4. Top queries since reset:
   ```sql
   SELECT calls, round(total_exec_time) AS total_ms, round(mean_exec_time, 1) AS mean_ms, query
   FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 10;
   ```

## Mitigate

| Situation | Action |
|-----------|--------|
| Runaway query | `SELECT pg_cancel_backend(<pid>);` (then `pg_terminate_backend` if needed) |
| Connection storm after a scale-out | Cap HPA `maxReplicas` temporarily; long-term add pooling (RDS Proxy) |
| Storage < 10 GiB and autoscaling at max | Raise `max_allocated_storage_gb` in Terraform and apply - change is online |
| Sustained CPU | Scale `db_instance_class` via Terraform. Multi-AZ instances fail over to the resized standby: expect ~60s of errors; schedule outside peak |

**Never** disable `deletion_protection` or restore over the live instance during an
incident. Point-in-time restores go to a new instance identifier.
