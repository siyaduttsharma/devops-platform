# vpc module

Three-tier VPC for an EKS-based platform.

| Tier     | Size (from /16) | Routing                         | Used by                  |
|----------|-----------------|---------------------------------|--------------------------|
| public   | /20 per AZ      | Internet gateway                | ALB/NLB, NAT gateways    |
| private  | /18 per AZ      | AZ-local NAT gateway            | EKS nodes, pods          |
| database | /22 per AZ      | Local only (+ S3 gateway route) | RDS                      |

Also provisions VPC flow logs, an S3 gateway endpoint and interface endpoints
for ECR, STS, CloudWatch Logs and Secrets Manager.

## Usage

```hcl
module "vpc" {
  source = "../../modules/vpc"

  name               = "platform-dev"
  cidr_block         = "10.10.0.0/16"
  azs                = ["us-east-1a", "us-east-1b", "us-east-1c"]
  cluster_name       = "platform-dev"
  single_nat_gateway = true
}
```

<!-- BEGIN_TF_DOCS -->
<!-- END_TF_DOCS -->
