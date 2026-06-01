variable "aws_region" {
  type    = string
  default = "us-west-2"
}

variable "aws_azs" {
  type = list(string)
  default = ["us-west-2a", "us-west-2b"]
}

variable "account_id" {
  description = "Account ID of the account to setup"
  type        = string
  default     = "336449003176"
}

variable "sml_server_image_tag" {
  description = "Tag of the SML server image in ECR to deploy"
  type        = string
  default     = "6.3.0"
}

variable "github_repo" {
  description = "GitHub repository in org/repo format for OIDC trust policy"
  type        = string
  default     = "PaulTitusB/FDL-Project"
}
