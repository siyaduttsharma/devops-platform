locals {
  name = "platform-${var.environment}"
}

data "aws_partition" "current" {}

module "vpc" {
  source = "../../modules/vpc"

  name               = local.name
  cidr_block         = var.vpc_cidr
  azs                = var.azs
  cluster_name       = local.name
  single_nat_gateway = var.single_nat_gateway
}

module "eks" {
  source = "../../modules/eks"

  cluster_name           = local.name
  kubernetes_version     = var.kubernetes_version
  vpc_id                 = module.vpc.vpc_id
  subnet_ids             = module.vpc.private_subnet_ids
  endpoint_public_access = var.endpoint_public_access
  public_access_cidrs    = var.public_access_cidrs
  admin_role_arns        = var.admin_role_arns
  node_groups            = var.node_groups
}

module "rds" {
  source = "../../modules/rds"

  identifier                 = "${local.name}-control-plane"
  vpc_id                     = module.vpc.vpc_id
  subnet_ids                 = module.vpc.database_subnet_ids
  allowed_security_group_ids = [module.eks.cluster_security_group_id]
  instance_class             = var.db_instance_class
  multi_az                   = var.db_multi_az
  deletion_protection        = var.db_deletion_protection
  backup_retention_days      = var.db_backup_retention_days
}

module "iam" {
  source = "../../modules/iam"

  name_prefix       = local.name
  oidc_provider_arn = module.eks.oidc_provider_arn
  oidc_issuer       = module.eks.oidc_issuer

  service_account_roles = {
    control-plane = {
      namespace       = "platform"
      service_account = "control-plane"
      statements = [
        {
          sid       = "ReadDatabaseSecret"
          actions   = ["secretsmanager:GetSecretValue", "secretsmanager:DescribeSecret"]
          resources = [module.rds.master_user_secret_arn]
        },
        {
          sid       = "ConnectWithIamAuth"
          actions   = ["rds-db:connect"]
          resources = ["arn:${data.aws_partition.current.partition}:rds-db:${var.region}:${var.account_id}:dbuser:${module.rds.instance_resource_id}/control_plane"]
        },
      ]
    }
  }

  github_oidc = {
    enabled           = true
    repository        = var.github_repository
    apply_environment = var.environment
    state_bucket_arn  = "arn:${data.aws_partition.current.partition}:s3:::${var.state_bucket}"
    lock_table_arn    = "arn:${data.aws_partition.current.partition}:dynamodb:${var.region}:${var.account_id}:table/${var.lock_table}"
    state_kms_key_arn = var.state_kms_key_arn
  }
}
