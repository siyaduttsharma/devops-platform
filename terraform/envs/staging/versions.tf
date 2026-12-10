terraform {
  required_version = ">= 1.7.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.70"
    }
    tls = {
      source  = "hashicorp/tls"
      version = "~> 4.0"
    }
  }

  # Partial configuration: values come from backend.hcl
  #   terraform init -backend-config=backend.hcl
  backend "s3" {
    key = "platform/terraform.tfstate"
  }
}

provider "aws" {
  region              = var.region
  allowed_account_ids = [var.account_id]

  default_tags {
    tags = {
      Project     = "devops-platform"
      Environment = var.environment
      ManagedBy   = "terraform"
      Repository  = "siyaduttsharma/devops-platform"
      CostCenter  = "platform-engineering"
    }
  }
}
