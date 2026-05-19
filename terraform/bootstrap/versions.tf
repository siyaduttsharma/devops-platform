terraform {
  required_version = ">= 1.7.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.70"
    }
  }

  # Bootstrap intentionally uses local state: it creates the remote backend
  # that every other root module depends on. Commit nothing from .terraform/.
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Project   = "devops-platform"
      Component = "terraform-state"
      ManagedBy = "terraform"
    }
  }
}
