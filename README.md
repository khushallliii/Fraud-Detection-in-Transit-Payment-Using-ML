# Fraud Detection Lab

A Python environment for building fraud detection models with the SymetryML GPU inference server.

---

## Prerequisites

Install [uv](https://docs.astral.sh/uv/), the Python package manager used by this project:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

That's it. uv manages Python itself, so no separate Python installation is needed.

---

## Getting started

```bash
# 1. Clone the repo
git clone https://github.com/PaulTitusB/FDL-Project.git
cd FDL-Project

# 2. Install dependencies (including JupyterLab)
uv sync --group notebooks

# 3. Launch JupyterLab
uv run jupyter lab
```

Then open `notebooks/getting_started.ipynb` to verify your connection to the SML server and start exploring.

---

## Downloading the lab data

The lab dataset lives in an S3 bucket. Your facilitator will give you an AWS Access Key ID and Secret Access Key for your IAM user.

### 1. Install the AWS CLI

Follow the [official install guide](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) for your operating system, then verify:

```bash
aws --version
```

### 2. Configure your credentials

```bash
aws configure --profile masabi-lab
# AWS Access Key ID:     <your key id>
# AWS Secret Access Key: <your secret key>
# Default region name:   us-west-2
# Default output format: json
```

### 3. Download the data

Sync the entire bucket to a local `data/` directory:

```bash
aws s3 sync s3://masabi-fraud-detection-lab-input data/ --profile masabi-lab
```

Or download a single file:

```bash
aws s3 cp s3://masabi-fraud-detection-lab-input/<filename> data/ --profile masabi-lab
```

### Loading data in a notebook

[boto3](https://boto3.amazonaws.com/v1/documentation/api/latest/index.html) is the official Python SDK for AWS. It lets you interact with any AWS service, including S3, directly from your code. You can use it to read files straight into a notebook without downloading them to disk first. It is already included in this project's dependencies.

In your notebook:

```python
import boto3
import pandas as pd

# Reuses the credentials from the 'masabi-lab' profile you configured with the AWS CLI
s3 = boto3.Session(profile_name="masabi-lab").client("s3", region_name="us-west-2")

obj = s3.get_object(Bucket="masabi-fraud-detection-lab-input", Key="<filename>")
df = pd.read_csv(obj["Body"])
```

### Filtering data with `load_dataset`

For most lab work you won't need the full dataset. The `load_dataset` helper uses
[S3 Select](https://docs.aws.amazon.com/AmazonS3/latest/userguide/selecting-content-from-objects.html)
to filter rows on AWS before they are transmitted, so only the slice you ask for
is downloaded.

```python
from fraud_detection_lab import load_dataset

# Load one week of purchase records — a few hundred thousand rows
df = load_dataset(
    "retail_ticket_purchases",
    start_date="2025-07-01",
    end_date="2025-07-07",
    columns=["purchase_id", "account_id", "total_value", "card_type", "local_fare_date"],
)
```

Available datasets: `"retail_activations"`, `"retail_ticket_purchases"`,
`"retail_tickets"`, `"validation_scans"`.

Omit `columns` to return all fields. To see what columns a dataset has:

```python
from fraud_detection_lab import COLUMNS

print(COLUMNS["retail_activations"])
```

The dataset covers **July–December 2025**. A single week across all four tables
is roughly 500 MB; a full month is roughly 3 GB.

> **Use the `limit` parameter when exploring.** Without it, S3 must scan the
> entire file (up to ~3 GB) before returning results. Pass `limit=1000` (or
> similar) while developing so queries return in seconds rather than minutes:
>
> ```python
> df = load_dataset(
>     "retail_ticket_purchases",
>     start_date="2025-07-01",
>     end_date="2025-07-07",
>     columns=["purchase_id", "account_id", "total_value"],
>     limit=1000,
> )
> ```
>
> Remove `limit` only when you need the full slice for final analysis.

---

## Connecting to the SML server

The lab uses [SymetryML](https://symetryml.io) (SML), a shared GPU-accelerated inference server. Your facilitator will give you the server URL and your credentials.

```python
import pymetry

pymetry.init_conf({
    "SERVER": "http://<server-url>",
    "SYM_KEY_ID": "<your-username>",
    "SYM_SECRET_KEY": "<your-secret-key>",
})
```

Once configured, you can use any `pymetry` API call. See `notebooks/getting_started.ipynb` for a working example.

---

## Adding packages

To add a Python package to your environment (e.g. `pandas`), use `uv`:

```bash
uv add pandas
uv sync --group notebooks
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for more.

---

## SML server availability

The SML server runs during lab hours and stops automatically each evening. If you find it unavailable, ask your facilitator or trigger the **Start SML Server** workflow from the Actions tab in GitHub.

---

## For Masabi staff

Infrastructure and operational documentation (AWS, Terraform, Docker, SML server management) is in [infrastructure/OPERATIONS.md](infrastructure/OPERATIONS.md).
