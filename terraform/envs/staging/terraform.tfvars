environment = "staging"
account_id  = "222222222222"
region      = "us-east-1"

vpc_cidr           = "10.20.0.0/16"
azs                = ["us-east-1a", "us-east-1b", "us-east-1c"]
single_nat_gateway = true

kubernetes_version     = "1.31"
endpoint_public_access = false
admin_role_arns        = ["arn:aws:iam::222222222222:role/PlatformAdmin"]

node_groups = {
  general = {
    instance_types = ["m6i.large", "m6a.large"]
    capacity_type  = "SPOT"
    min_size       = 3
    max_size       = 8
    desired_size   = 3
    labels         = { workload = "general" }
  }
}

db_instance_class        = "db.r6g.large"
db_multi_az              = true
db_backup_retention_days = 7

state_bucket      = "platform-tfstate-staging-222222222222"
lock_table        = "platform-tflock-staging"
state_kms_key_arn = "arn:aws:kms:us-east-1:222222222222:key/a83e7b42-19c6-4f0d-b5e8-62d9c1f4e7a3"
