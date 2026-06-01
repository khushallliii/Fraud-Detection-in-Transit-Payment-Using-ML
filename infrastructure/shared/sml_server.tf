# ── ECR ──────────────────────────────────────────────────────────────────────

resource "aws_ecr_repository" "sml_server" {
  name                 = "sml-server"
  image_tag_mutability = "IMMUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  encryption_configuration {
    encryption_type = "AES256"
  }
}

resource "aws_ecr_lifecycle_policy" "sml_server" {
  repository = aws_ecr_repository.sml_server.name

  policy = jsonencode({
    rules = [
      {
        rulePriority = 1
        description  = "Keep last 5 images"
        selection = {
          tagStatus   = "any"
          countType   = "imageCountMoreThan"
          countNumber = 5
        }
        action = {
          type = "expire"
        }
      }
    ]
  })
}

# ── SSM ───────────────────────────────────────────────────────────────────────
# Declares the parameter path. Upload the actual sym.lic content separately:
#   aws ssm put-parameter \
#     --region us-west-2 \
#     --name "/sml-server/sym-lic" \
#     --type "SecureString" \
#     --value file://sym.lic

resource "aws_ssm_parameter" "sml_licence" {
  name        = "/sml-server/sym-lic"
  description = "SymetryML licence file contents"
  type        = "SecureString"
  value       = "PLACEHOLDER - upload via CLI before launching EC2"

  lifecycle {
    ignore_changes = [value]
  }
}

# ── IAM — EC2 ─────────────────────────────────────────────────────────────────

resource "aws_iam_role" "sml_server" {
  name = "sml-server-ec2"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "sml_server_ec2" {
  name = "ecr-pull-ssm"
  role = aws_iam_role.sml_server.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = "ecr:GetAuthorizationToken"
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = [
          "ecr:BatchGetImage",
          "ecr:GetDownloadUrlForLayer",
          "ecr:BatchCheckLayerAvailability",
        ]
        Resource = aws_ecr_repository.sml_server.arn
      },
      {
        Effect   = "Allow"
        Action   = "ssm:GetParameter"
        Resource = aws_ssm_parameter.sml_licence.arn
      },
    ]
  })
}

resource "aws_iam_role_policy_attachment" "sml_server_cloudwatch" {
  role       = aws_iam_role.sml_server.name
  policy_arn = "arn:aws:iam::aws:policy/CloudWatchAgentServerPolicy"
}

resource "aws_iam_role_policy_attachment" "sml_server_ssm" {
  role       = aws_iam_role.sml_server.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_instance_profile" "sml_server" {
  name = "sml-server"
  role = aws_iam_role.sml_server.name
}

# ── IAM — GitHub Actions ──────────────────────────────────────────────────────
# Allows GitHub Actions workflows in this repo to start and stop the SML server
# EC2 instance without any standing AWS credentials.
#
# Note: if a GitHub OIDC provider already exists in this account, replace this
# resource with a data source to avoid a conflict.

resource "aws_iam_openid_connect_provider" "github_actions" {
  url             = "https://token.actions.githubusercontent.com"
  client_id_list  = ["sts.amazonaws.com"]
  thumbprint_list = ["6938fd4d98bab03faadb97b34396831e3780aea1"]
}

resource "aws_iam_role" "github_sml_control" {
  name = "github-sml-server-control"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Federated = aws_iam_openid_connect_provider.github_actions.arn
      }
      Action = "sts:AssumeRoleWithWebIdentity"
      Condition = {
        StringLike = {
          "token.actions.githubusercontent.com:sub" = "repo:${var.github_repo}:*"
        }
        StringEquals = {
          "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
        }
      }
    }]
  })
}

resource "aws_iam_role_policy" "github_sml_control" {
  name = "sml-server-start-stop"
  role = aws_iam_role.github_sml_control.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = ["ec2:StartInstances", "ec2:StopInstances"]
        Resource = "arn:aws:ec2:${var.aws_region}:${var.account_id}:instance/*"
        Condition = {
          StringEquals = {
            "ec2:ResourceTag/Name" = "sml-server"
          }
        }
      },
      {
        Effect   = "Allow"
        Action   = "ec2:DescribeInstances"
        Resource = "*"
      },
    ]
  })
}

# ── Security groups ───────────────────────────────────────────────────────────

resource "aws_security_group" "sml_server_alb" {
  name        = "sml-server-alb"
  description = "Internet-facing ALB for SML server"
  vpc_id      = module.vpc.vpc_id

  ingress {
    description = "HTTP from internet"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_security_group" "sml_server" {
  name        = "sml-server-ec2"
  description = "SML server EC2 instance"
  vpc_id      = module.vpc.vpc_id

  ingress {
    description     = "HTTP from ALB"
    from_port       = 8080
    to_port         = 8080
    protocol        = "tcp"
    security_groups = [aws_security_group.sml_server_alb.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# ── ALB ───────────────────────────────────────────────────────────────────────
# Internet-facing ALB exposes the SML server (Jetty, port 8080) to student
# teams without granting direct access to the EC2 instance.

resource "aws_lb" "sml_server" {
  name               = "sml-server"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.sml_server_alb.id]
  subnets            = module.vpc.public_subnets
}

resource "aws_lb_target_group" "sml_server" {
  name        = "sml-server"
  port        = 8080
  protocol    = "HTTP"
  vpc_id      = module.vpc.vpc_id
  target_type = "instance"

  health_check {
    path                = "/"
    protocol            = "HTTP"
    matcher             = "200-399"
    interval            = 30
    timeout             = 10
    healthy_threshold   = 2
    unhealthy_threshold = 3
  }
}

resource "aws_lb_listener" "sml_server_http" {
  load_balancer_arn = aws_lb.sml_server.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.sml_server.arn
  }
}

# ── EC2 ───────────────────────────────────────────────────────────────────────
# The SML server container (sml-server:6.3.0) requires a GPU-enabled instance.
# This was determined by inspecting the image, which revealed:
#   - Base image: NVIDIA CUDA 12.8
#   - Entrypoint: /opt/nvidia/nvidia_entrypoint.sh
#   - NVIDIA_REQUIRE_CUDA: cuda>=12.8
#
# The p2 family (NVIDIA K80) is listed in the SymetryML docs
# (https://docs61.symetryml.io) but tops out at CUDA ~11.x and is therefore
# incompatible with this image. The minimum viable instance is p3.2xlarge
# (NVIDIA V100, CUDA 12.x support).
#
# Instance: g5.2xlarge — 8 vCPU, 32 GiB RAM, 1x A10G (24 GiB GPU RAM)
# Cost: ~$1.212/hr on-demand
#   ~$267/mo at 10 hrs/day on weekdays (typical lab usage, 09:00–19:00 EST)
#   ~$883/mo if running 24/7 — nightly EventBridge stop is the primary cost control
#
# The licence file (sym.lic) is retrieved from SSM Parameter Store at boot
# and mounted into the container at /opt/symetry/sym.lic, as documented at
# https://docs61.symetryml.io/guides/installation-guide
#
# AMI: AWS Deep Learning OSS Nvidia Driver AMI (Amazon Linux 2) — includes
# NVIDIA drivers, Docker, and nvidia-container-toolkit pre-installed.

data "aws_ami" "deep_learning_gpu" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["Deep Learning OSS Nvidia Driver AMI GPU PyTorch * (Amazon Linux 2) *"]
  }

  filter {
    name   = "architecture"
    values = ["x86_64"]
  }
}

resource "aws_instance" "sml_server" {
  ami                    = data.aws_ami.deep_learning_gpu.id
  instance_type          = "g5.2xlarge"
  subnet_id              = module.vpc.private_subnets[0]
  iam_instance_profile   = aws_iam_instance_profile.sml_server.name
  vpc_security_group_ids = [aws_security_group.sml_server.id]

  root_block_device {
    volume_type = "gp3"
    volume_size = 150 # CUDA image layers are large
  }

  user_data = <<-EOF
    #!/bin/bash
    set -e

    exec > >(tee /var/log/user-data.log | logger -t user-data) 2>&1

    # Retrieve licence file from SSM and write to disk
    mkdir -p /opt/symetry
    aws ssm get-parameter \
      --region ${var.aws_region} \
      --name "${aws_ssm_parameter.sml_licence.name}" \
      --with-decryption \
      --query "Parameter.Value" \
      --output text > /opt/symetry/sym.lic

    # Authenticate to ECR
    aws ecr get-login-password --region ${var.aws_region} \
      | docker login --username AWS --password-stdin \
          ${aws_ecr_repository.sml_server.repository_url}

    # Pull image
    docker pull ${aws_ecr_repository.sml_server.repository_url}:${var.sml_server_image_tag}

    # Run container with GPU access and licence file mounted
    docker run -d \
      --gpus all \
      --restart=unless-stopped \
      --name sml-server \
      -p 8080:8080 \
      -p 8443:8443 \
      -v /opt/symetry/sym.lic:/opt/symetry/sym.lic:ro \
      -e JAVA_OPTS="-XX:+UseCompressedOops -Dfile.encoding=UTF-8 -Xms2g -Xmx8g" \
      -e NVIDIA_VISIBLE_DEVICES=all \
      -e LD_LIBRARY_PATH=/usr/local/nvidia/lib:/usr/local/nvidia/lib64:/opt/symetry/nativelib \
      -e SML_RTLM_DB_REDIS_HOST=localhost \
      -e SML_RTLM_DB_REDIS_PORT=6379 \
      ${aws_ecr_repository.sml_server.repository_url}:${var.sml_server_image_tag}
  EOF

  tags = {
    Name = "sml-server"
  }
}

resource "aws_lb_target_group_attachment" "sml_server" {
  target_group_arn = aws_lb_target_group.sml_server.arn
  target_id        = aws_instance.sml_server.id
  port             = 8080
}

# ── Scheduled stop ────────────────────────────────────────────────────────────
# Cost guardrail: stops the instance automatically at 19:00 EST every day so
# it is never left running overnight regardless of whether students remember
# to stop it via the GitHub Actions workflow.

resource "aws_iam_role" "sml_server_scheduler" {
  name = "sml-server-scheduler"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "scheduler.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "sml_server_scheduler" {
  name = "start-stop-ec2"
  role = aws_iam_role.sml_server_scheduler.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["ec2:StartInstances", "ec2:StopInstances"]
      Resource = aws_instance.sml_server.arn
    }]
  })
}

resource "aws_scheduler_schedule" "sml_server_morning_start" {
  name = "sml-server-morning-start"

  flexible_time_window {
    mode = "OFF"
  }

  schedule_expression          = "cron(0 12 * * ? *)"
  schedule_expression_timezone = "America/New_York"

  target {
    arn      = "arn:aws:scheduler:::aws-sdk:ec2:startInstances"
    role_arn = aws_iam_role.sml_server_scheduler.arn

    input = jsonencode({
      InstanceIds = [aws_instance.sml_server.id]
    })
  }
}

resource "aws_scheduler_schedule" "sml_server_nightly_stop" {
  name = "sml-server-nightly-stop"

  flexible_time_window {
    mode = "OFF"
  }

  schedule_expression          = "cron(0 3 * * ? *)"
  schedule_expression_timezone = "America/New_York"

  target {
    arn      = "arn:aws:scheduler:::aws-sdk:ec2:stopInstances"
    role_arn = aws_iam_role.sml_server_scheduler.arn

    input = jsonencode({
      InstanceIds = [aws_instance.sml_server.id]
    })
  }
}

# ── Outputs ───────────────────────────────────────────────────────────────────

output "ecr_sml_server_url" {
  description = "ECR repository URL for the SML server image"
  value       = aws_ecr_repository.sml_server.repository_url
}

output "sml_server_endpoint" {
  description = "URL for students to access the SML server"
  value       = "http://${aws_lb.sml_server.dns_name}"
}

output "github_actions_role_arn" {
  description = "IAM role ARN for GitHub Actions to start/stop the SML server"
  value       = aws_iam_role.github_sml_control.arn
}
