variable "name_prefix" {
  description = "Prefix for all IAM role names, e.g. platform-dev."
  type        = string
}

variable "oidc_provider_arn" {
  description = "EKS cluster IAM OIDC provider ARN (from the eks module)."
  type        = string
}

variable "oidc_issuer" {
  description = "EKS OIDC issuer without scheme (from the eks module)."
  type        = string
}

variable "service_account_roles" {
  description = <<-EOT
    IRSA roles to create, keyed by short name. Each role is bound to exactly
    one namespace/service account and receives only the inline policy
    statements provided.
  EOT
  type = map(object({
    namespace       = string
    service_account = string
    statements = list(object({
      sid       = string
      actions   = list(string)
      resources = list(string)
    }))
  }))
  default = {}
}

variable "permissions_boundary_arn" {
  description = "Optional permissions boundary applied to every role created by this module."
  type        = string
  default     = null
}

variable "tags" {
  description = "Additional tags for all resources."
  type        = map(string)
  default     = {}
}

variable "github_oidc" {
  description = <<-EOT
    GitHub Actions OIDC configuration. When enabled, creates two CI roles:
    a read-only "plan" role usable from any branch/PR of the repository and
    an "apply" role restricted to the protected GitHub environment.
  EOT
  type = object({
    enabled           = bool
    repository        = string
    apply_environment = string
    create_provider   = optional(bool, true)
    state_bucket_arn  = string
    lock_table_arn    = string
    state_kms_key_arn = string
  })
  default = {
    enabled           = false
    repository        = ""
    apply_environment = ""
    state_bucket_arn  = ""
    lock_table_arn    = ""
    state_kms_key_arn = ""
  }
}
