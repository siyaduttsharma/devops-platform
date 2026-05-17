# 0002. Terraform with remote S3 state and per-environment roots

- **Status:** Accepted
- **Date:** 2026-12-10
- **Deciders:** platform-team

## Context

We manage three long-lived AWS environments (dev, staging, prod) in separate
AWS accounts. We need reproducible infrastructure, safe concurrent use by
CI and humans, and a small blast radius per change.

Options considered:

1. **Terraform workspaces** in a single root - simple, but every env shares
   the same backend credentials and code path; easy to apply to the wrong env.
2. **Terragrunt** - DRY, but adds another tool and abstraction layer.
3. **Per-environment root modules** calling shared versioned modules.

## Decision

Option 3. Each environment under `terraform/envs/<env>` is a thin root module
that composes reusable modules in `terraform/modules/`. State lives in an
encrypted, versioned S3 bucket per account with DynamoDB locking, created by a
one-off `terraform/bootstrap` root.

## Consequences

- Environment differences are explicit in `terraform.tfvars` and are reviewable.
- Some duplication of wiring code across env roots (accepted trade-off).
- CI assumes a distinct IAM role per environment via GitHub OIDC; no
  long-lived AWS keys exist.
