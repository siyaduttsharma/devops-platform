environment = "prod"
account_id  = "333333333333"
region      = "us-east-1"

vpc_cidr           = "10.30.0.0/16"
azs                = ["us-east-1a", "us-east-1b", "us-east-1c"]
single_nat_gateway = false # one NAT per AZ for HA egress

kubernetes_version     = "1.31"
endpoint_public_access = false
admin_role_arns        = ["arn:aws:iam::333333333333:role/PlatformAdmin"]

node_groups = {
  system = {
    instance_types = ["m6i.large"]
    min_size       = 3
    max_size       = 6
    desired_size   = 3
    labels         = { workload = "system" }
    taints = [{
      key    = "CriticalAddonsOnly"
      value  = "true"
      effect = "NO_SCHEDULE"
    }]
  }
  general = {
    instance_types = ["m6i.xlarge", "m6a.xlarge"]
    min_size       = 3
    max_size       = 20
    desired_size   = 6
    disk_size_gb   = 100
    labels         = { workload = "general" }
  }
}

db_instance_class        = "db.r6g.xlarge"
db_multi_az              = true
db_backup_retention_days = 35

state_bucket      = "platform-tfstate-prod-333333333333"
lock_table        = "platform-tflock-prod"
state_kms_key_arn = "arn:aws:kms:us-east-1:333333333333:key/d2b94f61-7e3a-48c5-a0f9-3c5e8b1d6a27"
