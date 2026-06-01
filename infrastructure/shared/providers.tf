terraform {
  required_version = "1.14.6"

  backend "s3" {
    bucket       = "masabi-terraform-states-lab"
    key          = "fraud-detection-lab/shared.tfstate"
    region       = "us-west-2"
    use_lockfile = true
    encrypt      = true
  }

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "6.35.0"
    }
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Terraform   = "true"
      Environment = "fraud-detection-lab"
    }
  }
}
