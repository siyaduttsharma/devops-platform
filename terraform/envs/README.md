# Environment roots

| Env     | Account      | VPC CIDR     | NAT        | EKS API  | Nodes                         | RDS                    |
|---------|--------------|--------------|------------|----------|-------------------------------|------------------------|
| dev     | 111111111111 | 10.10.0.0/16 | single     | public*  | 2-5 x t3.large (spot)         | db.t4g.medium, single-AZ |
| staging | 222222222222 | 10.20.0.0/16 | single     | private  | 3-8 x m6i.large (spot)        | db.r6g.large, Multi-AZ |
| prod    | 333333333333 | 10.30.0.0/16 | per-AZ     | private  | system 3-6 + general 3-20     | db.r6g.xlarge, Multi-AZ |

\* restricted to corporate VPN CIDR.

Each root is intentionally identical apart from `terraform.tfvars` and
`backend.hcl`; CI fails if `main.tf`/`variables.tf` drift between them.

```bash
cd terraform/envs/dev
terraform init -backend-config=backend.hcl
terraform plan -out=tfplan
```
