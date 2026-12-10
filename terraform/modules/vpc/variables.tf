variable "name" {
  description = "Name prefix applied to all networking resources."
  type        = string
}

variable "cidr_block" {
  description = "IPv4 CIDR block for the VPC (a /16 is recommended)."
  type        = string

  validation {
    condition     = can(cidrnetmask(var.cidr_block))
    error_message = "cidr_block must be a valid IPv4 CIDR."
  }
}

variable "azs" {
  description = "Availability zones to spread subnets across (2-3 recommended)."
  type        = list(string)

  validation {
    condition     = length(var.azs) >= 2 && length(var.azs) <= 3
    error_message = "Between two and three AZs are supported: the subnet layout reserves CIDR space for at most three."
  }
}

variable "cluster_name" {
  description = "EKS cluster name, used for subnet discovery tags by the AWS Load Balancer Controller."
  type        = string
}

variable "tags" {
  description = "Additional tags for all resources."
  type        = map(string)
  default     = {}
}

variable "single_nat_gateway" {
  description = "Use one shared NAT gateway instead of one per AZ (cheaper, not HA - non-prod only)."
  type        = bool
  default     = false
}

variable "flow_log_retention_days" {
  description = "CloudWatch retention for VPC flow logs."
  type        = number
  default     = 30
}

variable "interface_endpoints" {
  description = "AWS services to expose through interface VPC endpoints (short names, e.g. ecr.api)."
  type        = list(string)
  default     = ["ecr.api", "ecr.dkr", "sts", "logs", "ec2", "elasticloadbalancing", "secretsmanager"]
}
