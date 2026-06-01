"""Tests for fraud_detection_lab.data."""

from collections.abc import Callable
from unittest.mock import MagicMock

import pandas as pd
import pytest

from fraud_detection_lab.data import COLUMNS, DatasetName, load_dataset

S3ClientFactory = Callable[[list[dict[str, object]]], MagicMock]


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def make_s3_client() -> S3ClientFactory:
    """Factory fixture: returns a mock S3 client with given payload events."""

    def factory(payload_events: list[dict[str, object]]) -> MagicMock:
        client = MagicMock()
        client.select_object_content.return_value = {"Payload": payload_events}
        return client

    return factory


def csv_records(*rows: str) -> list[dict[str, object]]:
    """Wrap raw CSV row strings as S3 Select Records events."""
    return [{"Records": {"Payload": "\n".join(rows).encode()}}]


# ---------------------------------------------------------------------------
# SQL expression
# ---------------------------------------------------------------------------


def test_sql_uses_star_when_no_columns_specified(
    make_s3_client: S3ClientFactory,
) -> None:
    client = make_s3_client([])
    load_dataset("retail_activations", "2025-07-01", "2025-07-07", s3_client=client)
    call_kwargs = client.select_object_content.call_args.kwargs
    assert call_kwargs["Expression"].startswith("SELECT * FROM")


def test_sql_projects_requested_columns(make_s3_client: S3ClientFactory) -> None:
    client = make_s3_client([])
    load_dataset(
        "retail_activations",
        "2025-07-01",
        "2025-07-07",
        columns=["account_id", "local_fare_date"],
        s3_client=client,
    )
    call_kwargs = client.select_object_content.call_args.kwargs
    assert "s.account_id, s.local_fare_date" in call_kwargs["Expression"]


def test_sql_filters_by_date_range(make_s3_client: S3ClientFactory) -> None:
    client = make_s3_client([])
    load_dataset("retail_tickets", "2025-08-01", "2025-08-31", s3_client=client)
    expr = client.select_object_content.call_args.kwargs["Expression"]
    assert "local_fare_date BETWEEN '2025-08-01' AND '2025-08-31'" in expr


# ---------------------------------------------------------------------------
# S3 request parameters
# ---------------------------------------------------------------------------


def test_requests_correct_bucket_and_key(make_s3_client: S3ClientFactory) -> None:
    client = make_s3_client([])
    load_dataset(
        "retail_ticket_purchases", "2025-07-01", "2025-07-01", s3_client=client
    )
    call_kwargs = client.select_object_content.call_args.kwargs
    assert call_kwargs["Bucket"] == "masabi-fraud-detection-lab-input"
    assert call_kwargs["Key"] == "retail_ticket_purchases.csv"


def test_uses_csv_input_with_header(make_s3_client: S3ClientFactory) -> None:
    client = make_s3_client([])
    load_dataset("validation_scans", "2025-07-01", "2025-07-01", s3_client=client)
    call_kwargs = client.select_object_content.call_args.kwargs
    assert call_kwargs["InputSerialization"] == {"CSV": {"FileHeaderInfo": "USE"}}


# ---------------------------------------------------------------------------
# Response assembly
# ---------------------------------------------------------------------------


def test_returns_dataframe_with_data_rows(make_s3_client: S3ClientFactory) -> None:
    client = make_s3_client(csv_records("acc1,2025-07-01", "acc2,2025-07-02"))
    df = load_dataset(
        "retail_activations",
        "2025-07-01",
        "2025-07-02",
        columns=["account_id", "local_fare_date"],
        s3_client=client,
    )
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 2
    assert list(df.columns) == ["account_id", "local_fare_date"]
    assert df["account_id"].tolist() == ["acc1", "acc2"]


def test_non_records_events_are_ignored(make_s3_client: S3ClientFactory) -> None:
    events: list[dict[str, object]] = [
        {"Records": {"Payload": b"acc1,2025-07-01\n"}},
        {"Stats": {"Details": {"BytesScanned": 100}}},
        {"End": {}},
    ]
    client = make_s3_client(events)
    df = load_dataset(
        "retail_activations",
        "2025-07-01",
        "2025-07-01",
        columns=["account_id", "local_fare_date"],
        s3_client=client,
    )
    assert len(df) == 1


def test_empty_response_returns_empty_dataframe_with_all_columns(
    make_s3_client: S3ClientFactory,
) -> None:
    client = make_s3_client([])
    df = load_dataset("retail_tickets", "2025-07-01", "2025-07-01", s3_client=client)
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 0
    assert list(df.columns) == COLUMNS["retail_tickets"]


def test_empty_response_with_column_filter_uses_requested_columns(
    make_s3_client: S3ClientFactory,
) -> None:
    client = make_s3_client([])
    df = load_dataset(
        "retail_tickets",
        "2025-07-01",
        "2025-07-01",
        columns=["ticket_id", "local_fare_date"],
        s3_client=client,
    )
    assert list(df.columns) == ["ticket_id", "local_fare_date"]


# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------


def test_raises_on_request_level_error(make_s3_client: S3ClientFactory) -> None:
    events: list[dict[str, object]] = [
        {
            "RequestLevelError": {
                "ErrorCode": "InternalError",
                "Message": "An internal error occurred.",
            }
        }
    ]
    client = make_s3_client(events)
    with pytest.raises(RuntimeError, match="InternalError"):
        load_dataset("retail_activations", "2025-07-01", "2025-07-01", s3_client=client)


# ---------------------------------------------------------------------------
# Limit
# ---------------------------------------------------------------------------


def test_sql_includes_limit_when_specified(make_s3_client: S3ClientFactory) -> None:
    client = make_s3_client([])
    load_dataset(
        "retail_activations", "2025-07-01", "2025-07-01", limit=5, s3_client=client
    )
    expr = client.select_object_content.call_args.kwargs["Expression"]
    assert expr.endswith("LIMIT 5")


def test_sql_omits_limit_when_not_specified(make_s3_client: S3ClientFactory) -> None:
    client = make_s3_client([])
    load_dataset("retail_activations", "2025-07-01", "2025-07-01", s3_client=client)
    expr = client.select_object_content.call_args.kwargs["Expression"]
    assert "LIMIT" not in expr


# ---------------------------------------------------------------------------
# Dataset names
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "dataset",
    [
        "retail_activations",
        "retail_ticket_purchases",
        "retail_tickets",
        "validation_scans",
    ],
)
def test_all_dataset_names_are_accepted(
    make_s3_client: S3ClientFactory, dataset: DatasetName
) -> None:
    client = make_s3_client([])
    load_dataset(dataset, "2025-07-01", "2025-07-01", s3_client=client)
    assert client.select_object_content.called
