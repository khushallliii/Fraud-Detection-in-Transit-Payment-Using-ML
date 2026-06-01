"""Helpers for loading lab data from S3 using S3 Select."""

from __future__ import annotations

import io
from typing import TYPE_CHECKING, Literal, cast

import boto3
import pandas as pd

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client

BUCKET = "masabi-fraud-detection-lab-input"
PROFILE = "masabi-lab"
REGION = "us-west-2"

DatasetName = Literal[
    "retail_activations",
    "retail_ticket_purchases",
    "retail_tickets",
    "validation_scans",
]

#: Columns available in each dataset.
COLUMNS: dict[DatasetName, list[str]] = {
    "retail_activations": [
        "brand", "server_timestamp", "active_uses", "client_uses_remaining",
        "fare_blocks", "purchase_id", "purchase_timestamp",
        "server_adjusted_device_timestamp", "source", "transport_modes",
        "account_id", "app_id", "channel", "origin", "destination", "device_id",
        "device_model", "device_timestamp", "ingest_uid", "expiry_timestamp",
        "ingest_timestamp", "num_of_people", "platform", "product_fare_type",
        "product_name", "product_ref", "rider_type", "tariff_id", "ticket_name",
        "ticket_id", "ticket_ref", "version_number", "local_fare_date",
    ],
    "retail_ticket_purchases": [
        "brand", "server_timestamp", "card_index_in_transaction",
        "cards_in_transaction", "fees", "nb_products", "nb_tickets",
        "product_refs", "psp_transaction_references", "account_id", "app_id",
        "card_type", "channel", "currency_code", "origin", "destination",
        "device_id", "device_model", "ingest_uid", "funding_source",
        "merchant_reference", "pan_first_six", "pan_last_four", "zip_code",
        "platform", "processing_psp", "product_name", "product_fare_type",
        "purchase_id", "rider_type", "tariff_id", "timezone", "total_value",
        "version_number", "error_code", "local_fare_date",
    ],
    "retail_tickets": [
        "brand", "server_timestamp", "available_via", "discount_id", "duration",
        "effective_purchase_timestamp", "fare_blocks", "fulfilment_type",
        "group_id", "journey_id", "last_activation_timestamp", "max_activations",
        "num_activations_so_far", "price_if_bought_alone", "product_description",
        "product_price", "start_timestamp", "transport_modes", "uses",
        "account_id", "app_id", "channel", "currency_code", "origin",
        "destination", "device_id", "device_model", "ingest_uid",
        "expiry_timestamp", "num_of_people", "platform", "product_fare_type",
        "product_name", "product_ref", "purchase_id", "rider_type", "tariff_id",
        "ticket_fare_type", "ticket_name", "ticket_id", "ticket_ref", "timezone",
        "version_number", "local_fare_date",
    ],
    "validation_scans": [
        "brand", "server_timestamp", "action", "action_name",
        "activation_timestamp", "application_name", "comments",
        "customer_product_reference", "deletion_timestamp", "origin",
        "destination", "device_id", "direction", "discount", "discount_name",
        "dynamic_barcode_timestamp", "entitlement", "fare_blocks",
        "issue_version", "ingest_uid", "media_channel", "num_of_people",
        "parent_product_id", "product_id", "product_name", "received_timestamp",
        "recommended_action", "recommended_action_name", "scan_duration_millis",
        "scan_id", "selected_for_validation", "source_scan_id", "ticket_format",
        "ticket_id", "user_id", "app_version", "device_model",
        "device_sync_latency", "device_timestamp", "device_type", "location",
        "media_type", "media_type_name", "platform_name", "scanned_at",
        "timezone", "vehicle_id", "local_fare_date",
    ],
}


def load_dataset(
    dataset: DatasetName,
    start_date: str,
    end_date: str,
    columns: list[str] | None = None,
    limit: int | None = None,
    *,
    s3_client: S3Client | None = None,
) -> pd.DataFrame:
    """Load a filtered slice of a lab dataset from S3.

    Uses S3 Select to push the date filter to AWS, so only matching rows are
    transmitted — no need to download the full dataset first.

    Args:
        dataset: One of ``"retail_activations"``, ``"retail_ticket_purchases"``,
            ``"retail_tickets"``, or ``"validation_scans"``.
        start_date: Inclusive start date in ``"YYYY-MM-DD"`` format.
        end_date: Inclusive end date in ``"YYYY-MM-DD"`` format.
        columns: Optional list of column names to return. Defaults to all columns.
            Use ``COLUMNS[dataset]`` to see what's available.
        s3_client: For testing only. Provide a pre-configured S3 client to use
            instead of creating one from the default AWS profile.

    Returns:
        A :class:`pandas.DataFrame` containing the matching rows.

    Example::

        from fraud_detection_lab import load_dataset

        df = load_dataset(
            "retail_ticket_purchases",
            start_date="2025-07-01",
            end_date="2025-07-07",
            columns=[
                "purchase_id", "account_id",
                "total_value", "card_type", "local_fare_date",
            ],
        )
    """
    col_expr = ", ".join(f"s.{c}" for c in columns) if columns else "*"
    sql = (
        f"SELECT {col_expr} FROM S3Object s "
        f"WHERE s.local_fare_date BETWEEN '{start_date}' AND '{end_date}'"
        + (f" LIMIT {limit}" if limit is not None else "")
    )

    s3 = s3_client or boto3.Session(profile_name=PROFILE).client(
        "s3", region_name=REGION
    )
    response = s3.select_object_content(
        Bucket=BUCKET,
        Key=f"{dataset}.csv",
        ExpressionType="SQL",
        Expression=sql,
        InputSerialization={"CSV": {"FileHeaderInfo": "USE"}},
        OutputSerialization={"CSV": {"RecordDelimiter": "\n"}},
    )

    chunks: list[bytes] = []
    for event in response["Payload"]:
        if "Records" in event:
            chunks.append(event["Records"]["Payload"])
        elif "RequestLevelError" in event:
            err = cast("dict[str, dict[str, str]]", event)["RequestLevelError"]
            raise RuntimeError(f"{err['ErrorCode']}: {err['Message']}")

    if not chunks:
        return pd.DataFrame(columns=columns or COLUMNS[dataset])

    header = ",".join(columns if columns else COLUMNS[dataset]) + "\n"
    return pd.read_csv(io.BytesIO(header.encode() + b"".join(chunks)))
