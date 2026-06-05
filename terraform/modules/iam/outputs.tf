output "service_account_role_arns" {
  description = "Map of IRSA role short name to role ARN, for eks.amazonaws.com/role-arn annotations."
  value       = { for k, r in aws_iam_role.irsa : k => r.arn }
}

output "github_plan_role_arn" {
  description = "Role assumed by GitHub Actions for terraform plan (read-only)."
  value       = try(aws_iam_role.gh_plan[0].arn, null)
}

output "github_apply_role_arn" {
  description = "Role assumed by GitHub Actions for terraform apply (protected environment only)."
  value       = try(aws_iam_role.gh_apply[0].arn, null)
}
