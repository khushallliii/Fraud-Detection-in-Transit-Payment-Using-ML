# S3 bucket for lab data inputs

resource "aws_s3_bucket" "lab_input" {
  bucket        = "masabi-fraud-detection-lab-input"
}

resource "aws_s3_bucket_public_access_block" "lab_input" {
  bucket = aws_s3_bucket.lab_input.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "lab_input" {
  bucket = aws_s3_bucket.lab_input.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_versioning" "lab_input" {
  bucket = aws_s3_bucket.lab_input.id

  versioning_configuration {
    status = "Disabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "lab_input" {
  bucket = aws_s3_bucket.lab_input.id

  rule {
    id     = "expire-incomplete"
    status = "Enabled"

    filter {
      prefix = "" # all files
    }

    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }
}

resource "aws_s3_bucket_policy" "lab_input" {
  bucket = aws_s3_bucket.lab_input.id
  policy = data.aws_iam_policy_document.lab_input_bucket_policy.json
}

data "aws_iam_policy_document" "lab_input_bucket_policy" {
  statement {
    sid    = "AllowMichallysonWrite"
    effect = "Allow"

    principals {
      type        = "AWS"
      identifiers = ["arn:aws:iam::944673021125:user/michallyson"]
    }

    actions = [
      "s3:ListBucketMultipartUploads",
      "s3:PutObject",
      "s3:AbortMultipartUpload",
      "s3:ListMultipartUploadParts",
    ]

    resources = [
      aws_s3_bucket.lab_input.arn,
      "${aws_s3_bucket.lab_input.arn}/*",
    ]
  }
}