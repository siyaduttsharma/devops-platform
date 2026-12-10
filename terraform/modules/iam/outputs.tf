output "service_account_role_arns" {
  description = "Map of IRSA role short name to role ARN, for eks.amazonaws.com/role-arn annotations."
  value       = { for k, r in aws_iam_role.irsa : k => r.arn }
}
