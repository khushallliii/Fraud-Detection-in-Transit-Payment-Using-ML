"""End-to-end tests for load_dataset against the real S3 dataset.

Run with: uv run pytest -m e2e
Requires the 'masabi-lab' AWS CLI profile to be configured.
"""

import pytest

from fraud_detection_lab.data import COLUMNS, DatasetName, load_dataset

DATASETS: list[DatasetName] = [
    "retail_activations",
    "retail_ticket_purchases",
    "retail_tickets",
    "validation_scans",
]

# A single day known to exist in the dataset
TEST_DATE = "2025-07-01"


@pytest.mark.e2e
@pytest.mark.parametrize("dataset", DATASETS)
def test_returns_rows_for_known_date(dataset: DatasetName) -> None:
    df = load_dataset(
        dataset,
        TEST_DATE,
        TEST_DATE,
        columns=["local_fare_date"],
        limit=1,
    )
    assert len(df) == 1, f"{dataset}: expected 1 row for {TEST_DATE}, got {len(df)}"


@pytest.mark.e2e
@pytest.mark.parametrize("dataset", DATASETS)
def test_columns_match_schema(dataset: DatasetName) -> None:
    df = load_dataset(dataset, TEST_DATE, TEST_DATE, limit=1)
    assert list(df.columns) == COLUMNS[dataset]


@pytest.mark.e2e
@pytest.mark.parametrize("dataset", DATASETS)
def test_date_filter_is_respected(dataset: DatasetName) -> None:
    start, end = "2025-07-01", "2025-07-03"
    df = load_dataset(
        dataset,
        start,
        end,
        columns=["local_fare_date"],
        limit=100,
    )
    assert df["local_fare_date"].between(start, end).all(), (
        f"{dataset}: rows found outside [{start}, {end}]"
    )


@pytest.mark.e2e
def test_column_projection_returns_only_requested_columns() -> None:
    columns = ["purchase_id", "account_id", "total_value", "local_fare_date"]
    df = load_dataset(
        "retail_ticket_purchases",
        TEST_DATE,
        TEST_DATE,
        columns=columns,
        limit=1,
    )
    assert list(df.columns) == columns
