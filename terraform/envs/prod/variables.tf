variable "environment" {
  description = "Environment name."
  type        = string
}

variable "account_id" {
  description = "AWS account ID this environment must be applied to (guards against wrong-account applies)."
  type        = string
}

variable "region" {
  description = "AWS region."
  type        = string
  default     = "us-east-1"
}

variable "vpc_cidr" {
  description = "VPC CIDR block."
  type        = string
}

variable "azs" {
  description = "Availability zones."
  type        = list(string)
}

variable "single_nat_gateway" {
  description = "Share one NAT gateway across AZs."
  type        = bool
}

variable "kubernetes_version" {
  description = "EKS Kubernetes version."
  type        = string
}

variable "endpoint_public_access" {
  description = "Expose the EKS API endpoint publicly."
  type        = bool
  default     = false
}

variable "public_access_cidrs" {
  description = "CIDRs allowed to reach a public EKS endpoint."
  type        = list(string)
  default     = []
}

variable "admin_role_arns" {
  description = "IAM roles granted cluster-admin."
  type        = list(string)
}

variable "node_groups" {
  description = "EKS managed node group definitions."
  type = map(object({
    instance_types = list(string)
    capacity_type  = optional(string, "ON_DEMAND")
    min_size       = number
    max_size       = number
    desired_size   = number
    disk_size_gb   = optional(number, 50)
    labels         = optional(map(string), {})
    taints = optional(list(object({
      key    = string
      value  = optional(string)
      effect = string
    })), [])
  }))
}

variable "db_instance_class" {
  description = "RDS instance class."
  type        = string
}

variable "db_multi_az" {
  description = "Enable RDS Multi-AZ."
  type        = bool
}

variable "db_deletion_protection" {
  description = "Enable RDS deletion protection."
  type        = bool
  default     = true
}

variable "db_backup_retention_days" {
  description = "RDS backup retention."
  type        = number
}

variable "github_repository" {
  description = "owner/repo allowed to assume CI roles."
  type        = string
  default     = "siyaduttsharma/devops-platform"
}

variable "state_bucket" {
  description = "Terraform state bucket name (from bootstrap)."
  type        = string
}

variable "lock_table" {
  description = "Terraform lock table name (from bootstrap)."
  type        = string
}

variable "state_kms_key_arn" {
  description = "KMS key ARN (not alias) encrypting state, from bootstrap output kms_key_arn."
  type        = string
}
