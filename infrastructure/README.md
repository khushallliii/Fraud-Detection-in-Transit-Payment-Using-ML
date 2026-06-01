# Infrastructure

Terraform configuration for the AWS account, split into two modules.

## bootstrap/

One-time setup. Creates the S3 bucket used to store Terraform remote state for the `shared/` module. Run once per account; state for this module is stored locally.

## shared/

Ongoing shared resources:

- **VPC** — multi-AZ VPC with public and private subnets
- **S3** — input bucket for lab data
- **SML server** — SymetryML GPU inference server:
  - ECR repository (`sml-server`)
  - EC2 `g5.2xlarge` with NVIDIA A10G GPU (CUDA 12.8)
  - Application Load Balancer (HTTP, port 80)
  - SSM Parameter Store entry for the licence file
  - IAM roles for EC2 instance profile and GitHub Actions OIDC
  - EventBridge Scheduler rules: start at 12:00 EST, stop at 03:00 EST

State is stored remotely in S3 (see `bootstrap/`).

To apply:

```bash
AWS_PROFILE=masabi-lab terraform -chdir=infrastructure/shared init
AWS_PROFILE=masabi-lab terraform -chdir=infrastructure/shared apply
```
