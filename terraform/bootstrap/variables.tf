variable "region" {
  description = "AWS region hosting the state bucket and lock table."
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment / account this backend serves (dev, staging, prod)."
  type        = string

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be one of dev, staging, prod."
  }
}

variable "state_bucket_prefix" {
  description = "Prefix for the state bucket name; account ID is appended for global uniqueness."
  type        = string
  default     = "platform-tfstate"
}

variable "noncurrent_version_retention_days" {
  description = "Days to keep non-current state object versions before expiry."
  type        = number
  default     = 90
}
