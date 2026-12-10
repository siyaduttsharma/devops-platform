output "cluster_name" {
  description = "EKS cluster name."
  value       = module.eks.cluster_name
}

output "cluster_endpoint" {
  description = "EKS API endpoint."
  value       = module.eks.cluster_endpoint
}

output "kubeconfig_command" {
  description = "Command to configure kubectl for this cluster."
  value       = "aws eks update-kubeconfig --region ${var.region} --name ${module.eks.cluster_name}"
}

output "database_endpoint" {
  description = "Control-plane PostgreSQL endpoint."
  value       = module.rds.endpoint
}

output "database_secret_arn" {
  description = "Secrets Manager ARN with database master credentials."
  value       = module.rds.master_user_secret_arn
}

output "control_plane_role_arn" {
  description = "IRSA role ARN for the control-plane service account."
  value       = module.iam.service_account_role_arns["control-plane"]
}

output "github_plan_role_arn" {
  description = "Role for terraform plan in CI."
  value       = module.iam.github_plan_role_arn
}

output "github_apply_role_arn" {
  description = "Role for terraform apply in CI."
  value       = module.iam.github_apply_role_arn
}

output "nat_public_ips" {
  description = "Egress IPs for third-party allow-lists."
  value       = module.vpc.nat_gateway_public_ips
}
