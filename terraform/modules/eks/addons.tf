resource "aws_eks_addon" "this" {
  for_each = var.addon_versions

  cluster_name                = aws_eks_cluster.this.name
  addon_name                  = each.key
  addon_version               = each.value
  resolve_conflicts_on_create = "OVERWRITE"
  resolve_conflicts_on_update = "PRESERVE"
  service_account_role_arn    = try(aws_iam_role.addon[each.key].arn, null)

  # The VPC CNI runs with network policy enforcement so Kubernetes
  # NetworkPolicy objects are honoured without a third-party CNI.
  configuration_values = each.key == "vpc-cni" ? jsonencode({
    enableNetworkPolicy = "true"
    env = {
      ENABLE_PREFIX_DELEGATION = "true"
      WARM_PREFIX_TARGET       = "1"
    }
  }) : null

  tags = var.tags

  # coredns and the EBS CSI driver need schedulable nodes.
  depends_on = [aws_eks_node_group.this]
}
