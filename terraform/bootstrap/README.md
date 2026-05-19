# Terraform bootstrap

Creates the remote-state backend for one AWS account:

- KMS key (rotation enabled) for state encryption
- Versioned, private, TLS-only S3 bucket with lifecycle expiry of old versions
- DynamoDB lock table (on-demand, PITR enabled)

Run once per account with an admin session:

```bash
cd terraform/bootstrap
terraform init
terraform apply -var environment=dev
terraform output -raw backend_config > ../envs/dev/backend.hcl
```

State for this root is kept locally and should be archived in the team vault.
