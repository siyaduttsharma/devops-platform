environment = "dev"
account_id  = "111111111111"
region      = "us-east-1"

vpc_cidr           = "10.10.0.0/16"
azs                = ["us-east-1a", "us-east-1b"]
single_nat_gateway = true

kubernetes_version     = "1.31"
endpoint_public_access = true
public_access_cidrs    = ["203.0.113.0/24"] # corporate VPN egress
admin_role_arns        = ["arn:aws:iam::111111111111:role/PlatformAdmin"]

node_groups = {
  general = {
    instance_types = ["t3.large", "t3a.large"]
    capacity_type  = "SPOT"
    min_size       = 2
    max_size       = 5
    desired_size   = 2
    labels         = { workload = "general" }
  }
}

db_instance_class        = "db.t4g.medium"
db_multi_az              = false
db_deletion_protection   = false
db_backup_retention_days = 3

state_bucket      = "platform-tfstate-dev-111111111111"
lock_table        = "platform-tflock-dev"
state_kms_key_arn = "arn:aws:kms:us-east-1:111111111111:key/5f1c2a9e-8b7d-4c3a-9e21-0d4b6a7f3c11"
