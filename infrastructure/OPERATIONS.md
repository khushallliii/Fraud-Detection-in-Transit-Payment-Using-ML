# Operations

Reference for Masabi staff managing the lab environment.

---

## SML Server

### Prerequisites

All commands in this section use the `masabi-lab` AWS CLI profile. If you haven't set it up yet, create an IAM access key for your user in the `masabi-lab` account and configure it:

```bash
aws configure --profile masabi-lab
# AWS Access Key ID: <your key id>
# AWS Secret Access Key: <your secret key>
# Default region name: us-west-2
# Default output format: json
```

### Overview

The lab uses [SymetryML](https://symetryml.io) (SML) — a GPU-accelerated ML inference server — as the shared backend for student team projects. Both teams connect to it using the `pymetry` SDK.

The server endpoint is the ALB DNS name. Retrieve it with:

```bash
AWS_PROFILE=masabi-lab terraform -chdir=infrastructure/shared output -raw sml_server_endpoint
```

### Infrastructure

| Component | Detail |
|---|---|
| ECR repository | `sml-server`, image tag `6.3.0` |
| EC2 instance | `g5.2xlarge` — 8 vCPU, 32 GiB RAM, NVIDIA A10G (24 GiB GPU) |
| AMI | AWS Deep Learning OSS Nvidia Driver AMI (Amazon Linux 2) |
| ALB | Internet-facing, port 80 → Jetty port 8080 |
| SSM Parameter | `/sml-server/sym-lic` (SecureString) — holds the licence file |
| Redis | Bundled inside the container; no external cache needed |

The `g5` family is required because the container image is built on NVIDIA CUDA 12.8. The older `p2` (K80) and `p3` (V100) families are listed in the SML docs but top out at CUDA 11.x and are incompatible with this image.

### Uploading the licence

The licence file must be stored in SSM before starting the EC2 instance:

```bash
aws ssm put-parameter \
  --region us-west-2 \
  --profile masabi-lab \
  --name "/sml-server/sym-lic" \
  --type "SecureString" \
  --value file://sym.lic \
  --overwrite
```

### Cost controls

At **$1.212/hr** on-demand, the g5.2xlarge costs approximately **$227/month** assuming a typical lab pattern of 15 hours/day (12:00–03:00 EST, ~187 hrs/month — 187 × $1.212 = $226.64). The ALB adds ~$16/month regardless of whether the instance is running. Running 24/7 would cost ~$883/month — the scheduled start/stop is the primary cost control.

The instance is started automatically at **12:00 EST** and stopped automatically at **03:00 EST** every day by EventBridge Scheduler rules. It can also be started and stopped manually.

**Via GitHub Actions** (no AWS credentials needed):

- `.github/workflows/sml-server-start.yml` — manual dispatch
- `.github/workflows/sml-server-stop.yml` — manual dispatch

The workflows require a repository variable `SML_CONTROL_ROLE_ARN` set to the IAM role ARN from `terraform output github_actions_role_arn`.

**Via AWS CLI:**

```bash
# Get the instance ID
INSTANCE_ID=$(AWS_PROFILE=masabi-lab aws ec2 describe-instances \
  --filters "Name=tag:Name,Values=sml-server" \
  --query "Reservations[0].Instances[0].InstanceId" \
  --output text)

# Start
AWS_PROFILE=masabi-lab aws ec2 start-instances --region us-west-2 --instance-ids "$INSTANCE_ID"

# Stop
AWS_PROFILE=masabi-lab aws ec2 stop-instances --region us-west-2 --instance-ids "$INSTANCE_ID"
```

### Accessing the container shell

There are no SSH keys. Access is via SSM Session Manager:

```bash
INSTANCE_ID=$(AWS_PROFILE=masabi-lab aws ec2 describe-instances \
  --filters "Name=tag:Name,Values=sml-server" \
  --query "Reservations[0].Instances[0].InstanceId" \
  --output text)

AWS_PROFILE=masabi-lab aws ssm start-session --target "$INSTANCE_ID"
```

Then from inside the instance:

```bash
docker exec -it $(docker ps -q) bash -l
```

The `-l` (login shell) flag is required — without it, Java is not on `PATH` and the admin CLI will not run.

### User management

Users can be created via the SML web interface or via `symetry-admin-cli.jar` inside the container. The web interface is the simpler option for day-to-day use.

**If using the CLI**, three JVM args are required. Without them the CLI uses the wrong AES key, which produces `BadPaddingException` errors at creation time and `decrypt user key` errors when the credentials are used:

```bash
java \
  -Dsym.lic.loc=/opt/symetry/sym.lic \
  -Dsml.redis.key=/var/redis/6379/redis.txt \
  -Dsym.war.loc=/opt/jettybase/webapps/symetry-rest.war \
  -jar /opt/symetry/symetry-admin-cli.jar <command>
```

Available CLI commands:

| Command | Description |
|---|---|
| `addUser <user> <expiry>` | Create a new user; expiry is in seconds (`7776000` = 90 days) |
| `newkey <user> <expiry>` | Rotate credentials for a user |
| `showCredentials` | Display all users with their key IDs and secret keys |

There is no `deleteUser` command. To invalidate a user's credentials, use `newkey`.

---

## Development environment

### Prerequisites

- [uv](https://docs.astral.sh/uv/) — Python package and project manager
- [Docker](https://docs.docker.com/get-docker/) — container runtime
- [tenv](https://github.com/tofuutils/tenv) — Terraform version manager (automatically uses the version pinned in `infrastructure/.terraform-version`)

### Setup

Install all dependencies including dev tools:

```bash
uv sync --group dev
```

### Code quality

```bash
make lint        # ruff — linting
make format      # black — formatting check
make typecheck   # mypy — strict type checking
make test        # pytest with branch coverage
make check       # all of the above (use before pushing)
make fix         # ruff --fix + black reformat
```

### Code governance

This project enforces a strict quality baseline. All checks must pass before code is merged.

- **Formatting**: [black](https://black.readthedocs.io), 88-char line length
- **Linting**: [ruff](https://docs.astral.sh/ruff/) — pycodestyle, pyflakes, isort, pep8-naming, pyupgrade, bugbear, comprehensions, simplify, type-checking, annotations, pathlib, perflint
- **Types**: [mypy](https://mypy.readthedocs.io) in strict mode — all public functions and methods must be fully annotated
- **Coverage**: branch coverage required; `make check` fails if coverage drops

Code must be formatted with black and pass all ruff rules without suppression. If a rule produces a false positive, disable it project-wide in `pyproject.toml` rather than adding inline `# noqa` comments.

### Commit messages

This project uses [Conventional Commits](https://www.conventionalcommits.org/). Every commit message must follow the format:

```
<type>(<scope>): <description>
```

| Type | When to use |
|---|---|
| `feat` | A new feature or behaviour |
| `fix` | A bug fix |
| `docs` | Documentation only |
| `chore` | Maintenance — dependencies, config, tooling |
| `build` | Build system or CI changes |
| `test` | Adding or updating tests |
| `refactor` | Code change that neither fixes a bug nor adds a feature |
| `perf` | Performance improvement |

Keep the description short (under 72 characters), in the imperative mood, and in lower case.

### Docker

```bash
make build       # build the image
make run         # run the container
```

The image uses a multi-stage build: dependencies are installed in a builder stage and only the compiled venv is copied to the final `python:3.14-slim` runtime image. The container runs as a non-root user.

### Terraform

Terraform configuration lives in `infrastructure/`. AWS credentials must be available in the environment. tenv will automatically install and use the Terraform version pinned in `infrastructure/.terraform-version`.

- **`bootstrap/`** — one-time setup of the S3 bucket used to store Terraform state. Run once per account.
- **`shared/`** — ongoing shared infrastructure (VPC, S3, SML server, etc.). State is stored remotely in S3.

```bash
AWS_PROFILE=masabi-lab terraform -chdir=infrastructure/shared init
AWS_PROFILE=masabi-lab terraform -chdir=infrastructure/shared apply
```

---

## Design decisions

### uv over pip / poetry / pipenv

uv is significantly faster than pip-based toolchains and produces a deterministic `uv.lock` file that pins the full dependency graph. Dev dependencies are declared in a `[dependency-groups]` section in `pyproject.toml` and installed only when needed (`uv sync --group dev`), keeping the production dependency set clean. All tools are invoked via `uv run` so they always use the project's pinned versions. No global installs are required.

### src layout

Source code lives under `src/` rather than at the project root. This is the recommended layout by the Python Packaging Authority and the default when initialising a project with uv. The key benefit is import isolation: without a `src/` directory, Python's module resolution can import the local source tree directly, meaning tests may pass against uninstalled code that would fail once packaged.

### ruff for linting

ruff replaces a collection of individual tools (flake8, isort, pyupgrade, and many plugins) with a single, fast binary. The enabled rule sets cover the most widely adopted community conventions. The full list is in `pyproject.toml`.

### mypy in strict mode

Annotations are required on every function and method (enforced by ruff's `ANN` rules), and mypy in strict mode verifies their correctness. The effect is a fully typed codebase where the type checker has the same authority as a compiler.

### black for formatting

black is non-configurable by design (beyond line length). This eliminates formatting debates entirely. `make fix` reformats the whole codebase in one step.

### Multi-stage Docker build

Two stages: a builder that installs uv, resolves dependencies, and pre-compiles `.pyc` files; and a runtime that receives only the compiled `.venv`. No build tools or source tree in the final image. The container runs as a non-root user (`app`, uid 1001).

### Terraform for infrastructure

Terraform manages AWS infrastructure as code, making it reproducible and reviewable. State for the `shared/` module is stored remotely in S3, making it safe for team use and CI pipelines.
