variable "identifier" {
  description = "RDS instance identifier."
  type        = string
}

variable "vpc_id" {
  description = "VPC hosting the database."
  type        = string
}

variable "subnet_ids" {
  description = "Isolated database subnet IDs."
  type        = list(string)
}

variable "allowed_security_group_ids" {
  description = "Security groups (e.g. EKS node/cluster SG) allowed to connect on 5432."
  type        = list(string)
}

variable "engine_version" {
  description = "PostgreSQL major.minor version."
  type        = string
  default     = "16.4"
}

variable "instance_class" {
  description = "Instance class, e.g. db.t4g.medium (dev) or db.r6g.large (prod)."
  type        = string
}

variable "allocated_storage_gb" {
  description = "Initial gp3 storage in GiB."
  type        = number
  default     = 50
}

variable "max_allocated_storage_gb" {
  description = "Upper bound for storage autoscaling in GiB."
  type        = number
  default     = 500
}

variable "database_name" {
  description = "Name of the initial database."
  type        = string
  default     = "platform"
}

variable "master_username" {
  description = "Master username; the password is generated and stored in Secrets Manager by RDS."
  type        = string
  default     = "platform_admin"
}

variable "multi_az" {
  description = "Deploy a synchronous standby in another AZ."
  type        = bool
  default     = true
}

variable "backup_retention_days" {
  description = "Automated backup retention period."
  type        = number
  default     = 14
}

variable "deletion_protection" {
  description = "Prevent accidental deletion of the instance."
  type        = bool
  default     = true
}

variable "performance_insights_retention_days" {
  description = "Performance Insights retention (7 is free tier)."
  type        = number
  default     = 7
}

variable "tags" {
  description = "Additional tags for all resources."
  type        = map(string)
  default     = {}
}
