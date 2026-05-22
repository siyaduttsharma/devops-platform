output "vpc_id" {
  description = "ID of the VPC."
  value       = aws_vpc.this.id
}

output "vpc_cidr_block" {
  description = "CIDR block of the VPC."
  value       = aws_vpc.this.cidr_block
}

output "public_subnet_ids" {
  description = "IDs of public subnets (one per AZ)."
  value       = aws_subnet.public[*].id
}

output "private_subnet_ids" {
  description = "IDs of private subnets for EKS nodes and pods."
  value       = aws_subnet.private[*].id
}

output "database_subnet_ids" {
  description = "IDs of isolated database subnets."
  value       = aws_subnet.database[*].id
}

output "nat_gateway_public_ips" {
  description = "Elastic IPs of NAT gateways (allow-list these with third parties)."
  value       = aws_eip.nat[*].public_ip
}

output "private_route_table_ids" {
  description = "IDs of private route tables (one per AZ)."
  value       = aws_route_table.private[*].id
}
