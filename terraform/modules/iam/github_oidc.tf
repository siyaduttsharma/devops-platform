# Keyless CI: GitHub Actions exchanges its OIDC token for short-lived AWS
# credentials. No static access keys exist anywhere in CI.
locals {
  gh_enabled = var.github_oidc.enabled
  gh_issuer  = "token.actions.githubusercontent.com"
}

data "aws_partition" "current" {}
data "aws_caller_identity" "current" {}

resource "aws_iam_openid_connect_provider" "github" {
  count = local.gh_enabled && var.github_oidc.create_provider ? 1 : 0

  url            = "https://${local.gh_issuer}"
  client_id_list = ["sts.amazonaws.com"]
  # AWS validates GitHub's certificate via its trusted CA library; the
  # thumbprint is required by the API but no longer used for verification.
  thumbprint_list = ["6938fd4d98bab03faadb97b34396831e3780aea1"]
  tags            = var.tags
}

locals {
  gh_provider_arn = local.gh_enabled ? (
    var.github_oidc.create_provider
    ? aws_iam_openid_connect_provider.github[0].arn
    : "arn:${data.aws_partition.current.partition}:iam::${data.aws_caller_identity.current.account_id}:oidc-provider/${local.gh_issuer}"
  ) : ""
}

data "aws_iam_policy_document" "gh_plan_assume" {
  count = local.gh_enabled ? 1 : 0

  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]

    principals {
      type        = "Federated"
      identifiers = [local.gh_provider_arn]
    }

    condition {
      test     = "StringEquals"
      variable = "${local.gh_issuer}:aud"
      values   = ["sts.amazonaws.com"]
    }

    condition {
      test     = "StringLike"
      variable = "${local.gh_issuer}:sub"
      values   = ["repo:${var.github_oidc.repository}:*"]
    }
  }
}

data "aws_iam_policy_document" "gh_apply_assume" {
  count = local.gh_enabled ? 1 : 0

  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]

    principals {
      type        = "Federated"
      identifiers = [local.gh_provider_arn]
    }

    condition {
      test     = "StringEquals"
      variable = "${local.gh_issuer}:aud"
      values   = ["sts.amazonaws.com"]
    }

    # Only jobs bound to the protected GitHub environment (with required
    # reviewers) may assume the apply role.
    condition {
      test     = "StringEquals"
      variable = "${local.gh_issuer}:sub"
      values   = ["repo:${var.github_oidc.repository}:environment:${var.github_oidc.apply_environment}"]
    }
  }
}

# Plan role: read-only on infrastructure plus state lock read/write.
data "aws_iam_policy_document" "gh_state" {
  count = local.gh_enabled ? 1 : 0

  statement {
    sid       = "StateBucketList"
    actions   = ["s3:ListBucket"]
    resources = [var.github_oidc.state_bucket_arn]
  }

  statement {
    sid       = "StateObjects"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
    resources = ["${var.github_oidc.state_bucket_arn}/*"]
  }

  statement {
    sid       = "StateLock"
    actions   = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:DeleteItem", "dynamodb:DescribeTable"]
    resources = [var.github_oidc.lock_table_arn]
  }

  statement {
    sid       = "StateKms"
    actions   = ["kms:Decrypt", "kms:Encrypt", "kms:GenerateDataKey"]
    resources = [var.github_oidc.state_kms_key_arn]
  }
}

resource "aws_iam_role" "gh_plan" {
  count = local.gh_enabled ? 1 : 0

  name                 = "${var.name_prefix}-github-plan"
  assume_role_policy   = data.aws_iam_policy_document.gh_plan_assume[0].json
  permissions_boundary = var.permissions_boundary_arn
  max_session_duration = 3600
  tags                 = var.tags
}

resource "aws_iam_role_policy_attachment" "gh_plan_readonly" {
  count = local.gh_enabled ? 1 : 0

  role       = aws_iam_role.gh_plan[0].name
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/ReadOnlyAccess"
}

resource "aws_iam_role_policy" "gh_plan_state" {
  count = local.gh_enabled ? 1 : 0

  name   = "terraform-state"
  role   = aws_iam_role.gh_plan[0].id
  policy = data.aws_iam_policy_document.gh_state[0].json
}

resource "aws_iam_role" "gh_apply" {
  count = local.gh_enabled ? 1 : 0

  name                 = "${var.name_prefix}-github-apply"
  assume_role_policy   = data.aws_iam_policy_document.gh_apply_assume[0].json
  permissions_boundary = var.permissions_boundary_arn
  max_session_duration = 3600
  tags                 = var.tags
}

# Apply needs broad rights to manage infrastructure. It is constrained by the
# trust policy (protected environment only) and the permissions boundary.
resource "aws_iam_role_policy_attachment" "gh_apply_admin" {
  count = local.gh_enabled ? 1 : 0

  role       = aws_iam_role.gh_apply[0].name
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/AdministratorAccess"
}

resource "aws_iam_role_policy" "gh_apply_state" {
  count = local.gh_enabled ? 1 : 0

  name   = "terraform-state"
  role   = aws_iam_role.gh_apply[0].id
  policy = data.aws_iam_policy_document.gh_state[0].json
}
