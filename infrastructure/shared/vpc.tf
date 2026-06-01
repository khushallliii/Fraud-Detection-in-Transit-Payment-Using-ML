module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "6.6.0"

  name = "lab"
  cidr = "172.16.0.0/16"

  azs             = var.aws_azs
  public_subnets  = ["172.16.0.0/24", "172.16.1.0/24"]
  private_subnets = ["172.16.10.0/24", "172.16.11.0/24"]

  enable_nat_gateway = true
  single_nat_gateway = true
}
