data "aws_caller_identity" "current" {}

check "aws_account" {
  assert {
    condition     = (var.account_id == data.aws_caller_identity.current.account_id)
    error_message = "The current AWS account ID (${data.aws_caller_identity.current.account_id} does not match the required account_id (${var.account_id})."
  }
}
