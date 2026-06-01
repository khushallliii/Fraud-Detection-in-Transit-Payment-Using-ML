"""Helpers for preparing and uploading SymetryML project data."""

from __future__ import annotations

from pathlib import Path
import re
from collections import Counter, deque
import csv
import os
import sqlite3
import tempfile

import pandas as pd
import pymetry
import pymetry.learn as pym_learn
import pymetry.project as pym_project
from pymetry.utilities.utils import execute_rest_call, pandas_df_to_sml_json


UC1_REQUIRED_COLUMNS = [
    "deviceId",
    "utcTime",
    "panFirstSix",
    "panLastFour",
]

UC2_REQUIRED_COLUMNS = [
    "eventType",
    "brand",
    "accountId",
    "ticketId",
    "utcTime",
    "activationTimestamp",
    "activationTimestampUTC",
    "deviceType",
    "scannedAt",
    "scanTime",
    "vehicleId",
    "latitude",
    "longitude",
]

UC4_REQUIRED_COLUMNS = [
    "brand",
    "accountId",
    "deviceId",
    "utcTime",
    "panFirstSix",
    "panLastFour",
    "zipCode",
    "fundingSource",
    "totalValue",
    "merchantReference",
    "cardTokenUc4",
]

UC1_ENGINEERED_FEATURE_COLUMNS = [
    "brand",
    "deviceId",
    "firstSeenUtc",
    "lastSeenUtc",
    "cards_per_device_1h",
    "cards_per_device_24h",
    "cards_per_device_7d",
    "cards_per_device_30d",
    "new_cards_entered_24h",
    "card_bin_diversity",
    "card_add_rate",
    "max_cards_any_hour",
]

UC1_EVENT_FEATURE_COLUMNS = [
    "eventType",
    "brand",
    "accountId",
    "purchaseId",
    "deviceId",
    "utcTime",
    "fundingSource",
    "merchantReference",
    "totalValue",
    "cardTokenUc1",
    "isNewCardEvent",
    "isDeclineEvent",
    "cards_per_device_1h",
    "cards_per_device_24h",
    "cards_per_device_7d",
    "cards_per_device_30d",
    "unique_new_cards_10m",
    "unique_new_cards_1h",
    "unique_new_cards_24h",
    "new_cards_entered_10m",
    "new_cards_entered_24h",
    "inter_arrival_rate",
    "cardsInTransaction",
    "nbTickets",
    "nbProducts",
    "rolling_decline_count",
    "cumulative_unique_cards",
    "unique_accounts_30d",
    "decline_ratio",
    "card_bin_diversity_7d",
    "card_bin_diversity",
    "card_add_rate",
    "max_cards_any_hour",
    "card_type_Visa",
    "card_type_MasterCard",
    "card_type_Amex",
    "channel_web",
    "channel_app",
    "channel_pos",
    "failed_txns_device_1h",
    "failed_txns_device_24h",
    "decline_rate_24h",
    "seconds_since_prev_new_card",
    "pattern_cards_per_device_low",
    "pattern_cards_per_device_high",
]

UC1_ENGINEERED_FEATURE_ATTR_TYPES = [
    "S",
    "S",
    "C",
    "C",
    "C",
    "C",
    "C",
    "C",
    "C",
    "C",
    "C",
    "C",
]

UC1_EVENT_FEATURE_ATTR_TYPES = [
    "S",
    "S",
    "S",
    "S",
    "S",
    "C",
    "S",
    "S",
    "C",
    "S",
    "C", "C", "C", "C", "C", "C", "C", "C", "C", "C",
    "C", "C", "C", "C", "C", "C", "C", "C", "C", "C",
    "C", "C", "C", "C", "C", "C", "C", "C", "C", "C",
    "C", "C", "C", "C", "C",
]

UC1_ENGINEERED_FEATURE_DTYPE_MAP = {
    "brand": "string",
    "deviceId": "string",
    "firstSeenUtc": "int64",
    "lastSeenUtc": "int64",
    "cards_per_device_1h": "int64",
    "cards_per_device_24h": "int64",
    "cards_per_device_7d": "int64",
    "cards_per_device_30d": "int64",
    "new_cards_entered_24h": "int64",
    "card_bin_diversity": "int64",
    "card_add_rate": "float64",
    "max_cards_any_hour": "int64",
}

UC1_EVENT_FEATURE_DTYPE_MAP = {
    "eventType": "string",
    "brand": "string",
    "accountId": "string",
    "purchaseId": "string",
    "deviceId": "string",
    "utcTime": "int64",
    "fundingSource": "string",
    "merchantReference": "string",
    "totalValue": "float64",
    "cardTokenUc1": "string",
    "isNewCardEvent": "int64",
    "isDeclineEvent": "int64",
    "cards_per_device_1h": "int64",
    "cards_per_device_24h": "int64",
    "cards_per_device_7d": "int64",
    "cards_per_device_30d": "int64",
    "unique_new_cards_10m": "int64",
    "unique_new_cards_1h": "int64",
    "unique_new_cards_24h": "int64",
    "new_cards_entered_10m": "int64",
    "new_cards_entered_24h": "int64",
    "inter_arrival_rate": "float64",
    "cardsInTransaction": "int64",
    "nbTickets": "int64",
    "nbProducts": "int64",
    "rolling_decline_count": "int64",
    "cumulative_unique_cards": "int64",
    "unique_accounts_30d": "int64",
    "decline_ratio": "float64",
    "card_bin_diversity_7d": "int64",
    "card_bin_diversity": "int64",
    "card_add_rate": "float64",
    "max_cards_any_hour": "int64",
    "card_type_Visa": "int64",
    "card_type_MasterCard": "int64",
    "card_type_Amex": "int64",
    "channel_web": "int64",
    "channel_app": "int64",
    "channel_pos": "int64",
    "failed_txns_device_1h": "int64",
    "failed_txns_device_24h": "int64",
    "decline_rate_24h": "float64",
    "seconds_since_prev_new_card": "float64",
    "pattern_cards_per_device_low": "int64",
    "pattern_cards_per_device_high": "int64",
}

UC3_EVENT_FEATURE_COLUMNS = [
    "eventType",
    "brand",
    "accountId",
    "purchaseId",
    "deviceId",
    "utcTime",
    "fundingSource",
    "merchantReference",
    "totalValue",
    "zipCode",
    "cardTokenUc3",
    "isNewCardEvent",
    "isDeclineEvent",
    "unique_zips_device_10m",
    "unique_zips_device_1h",
    "unique_zips_device_12h",
    "unique_zips_device_24h",
    "unique_zips_device_7d",
    "cumulative_unique_zips",
    "unique_cards_device_1h",
    "unique_cards_device_24h",
    "unique_cards_device_30d",
    "unique_accounts_1h",
    "unique_accounts_24h",
    "unique_accounts_30d",
    "new_cards_device_10m",
    "new_cards_device_24h",
    "card_add_rate_7d",
    "unique_zips_card_1h",
    "unique_zips_card_24h",
    "zip_change_count_10m",
    "zip_change_count_24h",
    "zip_velocity_10m",
    "zip_velocity_1h",
    "failed_txns_device_1h",
    "failed_txns_device_24h",
    "decline_rate_24h",
    "rolling_decline_count",
    "fail_then_success_flag",
    "same_card_multi_zip_24h",
    "same_account_multi_zip_24h",
    "new_card_fail_ratio_24h",
    "unique_cards_per_zip_24h",
    "merchant_zip_diversity_24h",
    "merchant_account_diversity_24h",
    "seconds_since_prev_zip_change",
    "seconds_since_prev_event",
    "max_unique_zips_any_hour",
    "card_type_Visa",
    "card_type_MasterCard",
    "card_type_Amex",
    "channel_web",
    "channel_app",
    "channel_pos",
    "pattern_zip_velocity_low",
    "pattern_zip_velocity_high",
]

UC3_EVENT_FEATURE_ATTR_TYPES = (
    ["S", "S", "S", "S", "S", "C", "S", "S", "C", "S", "S"]
    + ["C"] * (len(UC3_EVENT_FEATURE_COLUMNS) - 11)
)

UC3_EVENT_FEATURE_DTYPE_MAP = {
    "eventType": "string",
    "brand": "string",
    "accountId": "string",
    "purchaseId": "string",
    "deviceId": "string",
    "utcTime": "int64",
    "fundingSource": "string",
    "merchantReference": "string",
    "totalValue": "float64",
    "zipCode": "string",
    "cardTokenUc3": "string",
    "isNewCardEvent": "int64",
    "isDeclineEvent": "int64",
    "unique_zips_device_10m": "int64",
    "unique_zips_device_1h": "int64",
    "unique_zips_device_12h": "int64",
    "unique_zips_device_24h": "int64",
    "unique_zips_device_7d": "int64",
    "cumulative_unique_zips": "int64",
    "unique_cards_device_1h": "int64",
    "unique_cards_device_24h": "int64",
    "unique_cards_device_30d": "int64",
    "unique_accounts_1h": "int64",
    "unique_accounts_24h": "int64",
    "unique_accounts_30d": "int64",
    "new_cards_device_10m": "int64",
    "new_cards_device_24h": "int64",
    "card_add_rate_7d": "float64",
    "unique_zips_card_1h": "int64",
    "unique_zips_card_24h": "int64",
    "zip_change_count_10m": "int64",
    "zip_change_count_24h": "int64",
    "zip_velocity_10m": "float64",
    "zip_velocity_1h": "float64",
    "failed_txns_device_1h": "int64",
    "failed_txns_device_24h": "int64",
    "decline_rate_24h": "float64",
    "rolling_decline_count": "int64",
    "fail_then_success_flag": "int64",
    "same_card_multi_zip_24h": "int64",
    "same_account_multi_zip_24h": "int64",
    "new_card_fail_ratio_24h": "float64",
    "unique_cards_per_zip_24h": "int64",
    "merchant_zip_diversity_24h": "int64",
    "merchant_account_diversity_24h": "int64",
    "seconds_since_prev_zip_change": "float64",
    "seconds_since_prev_event": "float64",
    "max_unique_zips_any_hour": "int64",
    "card_type_Visa": "int64",
    "card_type_MasterCard": "int64",
    "card_type_Amex": "int64",
    "channel_web": "int64",
    "channel_app": "int64",
    "channel_pos": "int64",
    "pattern_zip_velocity_low": "int64",
    "pattern_zip_velocity_high": "int64",
}

UC4_ENGINEERED_FEATURE_COLUMNS = [
    "brand",
    "cardTokenUc4",
    "firstSeenUtc",
    "lastSeenUtc",
    "observedDays",
    "txnCount",
    "txnCount24hPeak",
    "txnCount7dPeak",
    "devicesPerCard24h",
    "devicesPerCard7d",
    "devicesPerCard30d",
    "accountsPerCard24h",
    "accountsPerCard7d",
    "accountsPerCard30d",
    "zipsPerCard24h",
    "zipsPerCard7d",
    "fundingSourcesPerCard30d",
    "declinedTxns24hPeak",
    "declineRate24hPeak",
    "newDevices7dPeak",
    "newAccounts30d",
    "simultaneousDevices1h",
    "secondsSincePrevDeviceChangeMin",
    "secondsSincePrevAccountChangeMin",
    "secondsSincePrevZipChangeMin",
    "accountAddRate30d",
    "amountMean",
    "amountMax",
    "card_on_flagged_device",
]

UC4_ENGINEERED_FEATURE_ATTR_TYPES = ["S", "S"] + ["C"] * (len(UC4_ENGINEERED_FEATURE_COLUMNS) - 2)

UC4_ENGINEERED_FEATURE_DTYPE_MAP = {
    "brand": "string",
    "cardTokenUc4": "string",
    "firstSeenUtc": "int64",
    "lastSeenUtc": "int64",
    "observedDays": "int64",
    "txnCount": "int64",
    "txnCount24hPeak": "int64",
    "txnCount7dPeak": "int64",
    "devicesPerCard24h": "int64",
    "devicesPerCard7d": "int64",
    "devicesPerCard30d": "int64",
    "accountsPerCard24h": "int64",
    "accountsPerCard7d": "int64",
    "accountsPerCard30d": "int64",
    "zipsPerCard24h": "int64",
    "zipsPerCard7d": "int64",
    "fundingSourcesPerCard30d": "int64",
    "declinedTxns24hPeak": "int64",
    "declineRate24hPeak": "float64",
    "newDevices7dPeak": "int64",
    "newAccounts30d": "int64",
    "simultaneousDevices1h": "int64",
    "secondsSincePrevDeviceChangeMin": "float64",
    "secondsSincePrevAccountChangeMin": "float64",
    "secondsSincePrevZipChangeMin": "float64",
    "accountAddRate30d": "float64",
    "amountMean": "float64",
    "amountMax": "float64",
    "card_on_flagged_device": "int64",
}

UC4_EVENT_FEATURE_COLUMNS = [
    "eventType",
    "brand",
    "accountId",
    "purchaseId",
    "deviceId",
    "utcTime",
    "fundingSource",
    "merchantReference",
    "totalValue",
    "zipCode",
    "cardTokenUc4",
    "physicalCardToken",
    "isDeclineEvent",
    "devices_per_card_24h",
    "devices_per_card_7d",
    "devices_per_card_30d",
    "accounts_per_card_7d",
    "accounts_per_card_30d",
    "simultaneous_devices",
    "device_add_rate",
    "card_on_flagged_device",
    "txns_per_card_24h",
    "txns_per_card_7d",
    "unique_merchants_card_24h",
    "unique_merchants_card_7d",
    "funding_sources_per_card_30d",
    "failed_txns_card_24h",
    "decline_rate_card_24h",
    "seconds_since_prev_card_event",
    "seconds_since_prev_new_device",
    "days_since_first_card_seen",
    "max_devices_any_hour_24h",
    "physical_card_devices_24h",
    "physical_card_devices_30d",
    "physical_card_zips_24h",
    "physical_card_zips_30d",
    "same_physical_card_multi_zip_24h",
]

UC4_EVENT_FEATURE_ATTR_TYPES = [
    "S",  # eventType
    "S",  # brand
    "S",  # accountId
    "S",  # purchaseId
    "S",  # deviceId
    "C",  # utcTime
    "S",  # fundingSource
    "S",  # merchantReference
    "C",  # totalValue
    "S",  # zipCode
    "S",  # cardTokenUc4
    "S",  # physicalCardToken
] + ["C"] * (len(UC4_EVENT_FEATURE_COLUMNS) - 12)

UC4_EVENT_FEATURE_DTYPE_MAP = {
    "eventType": "string",
    "brand": "string",
    "accountId": "string",
    "purchaseId": "string",
    "deviceId": "string",
    "utcTime": "int64",
    "fundingSource": "string",
    "merchantReference": "string",
    "totalValue": "float64",
    "zipCode": "string",
    "cardTokenUc4": "string",
    "physicalCardToken": "string",
    "isDeclineEvent": "int64",
    "devices_per_card_24h": "int64",
    "devices_per_card_7d": "int64",
    "devices_per_card_30d": "int64",
    "accounts_per_card_7d": "int64",
    "accounts_per_card_30d": "int64",
    "simultaneous_devices": "int64",
    "device_add_rate": "float64",
    "card_on_flagged_device": "int64",
    "txns_per_card_24h": "int64",
    "txns_per_card_7d": "int64",
    "unique_merchants_card_24h": "int64",
    "unique_merchants_card_7d": "int64",
    "funding_sources_per_card_30d": "int64",
    "failed_txns_card_24h": "int64",
    "decline_rate_card_24h": "float64",
    "seconds_since_prev_card_event": "float64",
    "seconds_since_prev_new_device": "float64",
    "days_since_first_card_seen": "float64",
    "max_devices_any_hour_24h": "int64",
    "physical_card_devices_24h": "int64",
    "physical_card_devices_30d": "int64",
    "physical_card_zips_24h": "int64",
    "physical_card_zips_30d": "int64",
    "same_physical_card_multi_zip_24h": "int64",
}


def prepare_uc1_index_dataframe(csv_path: str | Path) -> pd.DataFrame:
    """Return a UC1-only dataframe using the required research fields."""
    source = Path(csv_path)
    df = pd.read_csv(
        source,
        usecols=["device_id", "server_timestamp", "pan_first_six", "pan_last_four"],
        dtype={
            "device_id": "string",
            "server_timestamp": "string",
            "pan_first_six": "string",
            "pan_last_four": "string",
        },
    )

    parsed_timestamp = pd.to_datetime(df["server_timestamp"], utc=True, errors="coerce")

    cleaned = pd.DataFrame(
        {
            "deviceId": df["device_id"].str.strip(),
            "utcTime": parsed_timestamp.map(
                lambda value: pd.NA if pd.isna(value) else value.value // 1_000_000
            ),
            "panFirstSix": df["pan_first_six"].str.strip().str.zfill(6),
            "panLastFour": df["pan_last_four"].str.strip().str.zfill(4),
        }
    )

    cleaned = cleaned.dropna(subset=UC1_REQUIRED_COLUMNS)
    cleaned = cleaned.loc[(cleaned["deviceId"] != "")]
    cleaned = cleaned.astype(
        {
            "deviceId": "string",
            "utcTime": "int64",
            "panFirstSix": "string",
            "panLastFour": "string",
        }
    )
    return cleaned


def write_uc1_index_csv(input_csv_path: str | Path, output_csv_path: str | Path) -> Path:
    """Write the cleaned UC1-only CSV and return its path."""
    output_path = Path(output_csv_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned = prepare_uc1_index_dataframe(input_csv_path)
    cleaned.to_csv(output_path, index=False)
    return output_path


def prepare_uc1_feature_dataframe(csv_path: str | Path) -> pd.DataFrame:
    """Return a UC1 dataframe with the required index plus supporting features."""
    source = Path(csv_path)
    df = pd.read_csv(
        source,
        usecols=[
            "brand",
            "account_id",
            "channel",
            "card_type",
            "cards_in_transaction",
            "nb_tickets",
            "nb_products",
            "device_id",
            "server_timestamp",
            "pan_first_six",
            "pan_last_four",
            "funding_source",
            "total_value",
            "merchant_reference",
        ],
        dtype={
            "brand": "string",
            "account_id": "string",
            "device_id": "string",
            "server_timestamp": "string",
            "pan_first_six": "string",
            "pan_last_four": "string",
            "funding_source": "string",
            "merchant_reference": "string",
        },
    )
    parsed_timestamp = pd.to_datetime(df["server_timestamp"], utc=True, errors="coerce")
    cleaned = pd.DataFrame(
        {
            "brand": df["brand"].str.strip(),
            "accountId": df["account_id"].str.strip(),
            "deviceId": df["device_id"].str.strip(),
            "utcTime": parsed_timestamp.map(
                lambda value: pd.NA if pd.isna(value) else value.value // 1_000_000
            ),
            "panFirstSix": df["pan_first_six"].str.strip().str.zfill(6),
            "panLastFour": df["pan_last_four"].str.strip().str.zfill(4),
            "fundingSource": df["funding_source"].str.strip(),
            "totalValue": pd.to_numeric(df["total_value"], errors="coerce"),
            "merchantReference": df["merchant_reference"].str.strip(),
            "cardTokenUc1": (
                df["pan_first_six"].str.strip().str.zfill(6)
                + ":"
                + df["pan_last_four"].str.strip().str.zfill(4)
            ),
        }
    )
    cleaned = cleaned.dropna(subset=["deviceId", "utcTime", "panFirstSix", "panLastFour"])
    cleaned = cleaned.loc[cleaned["deviceId"] != ""]
    return cleaned


def write_uc1_feature_csv(input_csv_path: str | Path, output_csv_path: str | Path) -> Path:
    output_path = Path(output_csv_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    prepare_uc1_feature_dataframe(input_csv_path).to_csv(output_path, index=False)
    return output_path


def _shrink_counter(counter: Counter[str], key: str) -> None:
    counter[key] -= 1
    if counter[key] <= 0:
        del counter[key]


def _clean_string(series: pd.Series) -> pd.Series:
    return series.fillna("").astype("string").str.strip()


def write_uc1_feature_matrix_csv(input_csv_path: str | Path, output_csv_path: str | Path) -> Path:
    """Write the engineered UC1 device-level feature matrix from the research plan."""
    source = Path(input_csv_path)
    output_path = Path(output_csv_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(
        source,
        usecols=[
            "brand",
            "device_id",
            "server_timestamp",
            "pan_first_six",
            "pan_last_four",
            "funding_source",
        ],
        dtype="string",
    )
    df = df.dropna(subset=["device_id", "server_timestamp", "pan_first_six", "pan_last_four"])
    df["device_id"] = df["device_id"].str.strip()
    df = df.loc[df["device_id"] != ""].copy()
    df["utcTime"] = (
        pd.to_datetime(df["server_timestamp"], utc=True, errors="coerce")
        .map(lambda value: pd.NA if pd.isna(value) else value.value // 1_000_000)
    )
    df = df.dropna(subset=["utcTime"]).copy()
    df["utcTime"] = df["utcTime"].astype("int64")
    df["pan_first_six"] = df["pan_first_six"].str.strip().str.zfill(6)
    df["pan_last_four"] = df["pan_last_four"].str.strip().str.zfill(4)
    df["card_token"] = df["pan_first_six"] + ":" + df["pan_last_four"]
    df["is_new_card"] = df["funding_source"].fillna("").str.strip().eq("New")
    df = df.sort_values(["device_id", "utcTime"], kind="mergesort")

    one_hour = 3_600_000
    one_day = 86_400_000
    seven_days = 7 * one_day
    thirty_days = 30 * one_day

    with output_path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=UC1_ENGINEERED_FEATURE_COLUMNS)
        writer.writeheader()

        for device_id, group in df.groupby("device_id", sort=False):
            times = group["utcTime"].tolist()
            brands = group["brand"].fillna("").tolist()
            card_tokens = group["card_token"].tolist()
            bins = group["pan_first_six"].tolist()
            is_new = group["is_new_card"].tolist()

            win_1h: deque[tuple[int, str]] = deque()
            win_24h: deque[tuple[int, str, bool, int]] = deque()
            win_7d: deque[tuple[int, str, str, bool]] = deque()
            win_30d: deque[tuple[int, str]] = deque()
            hour_counts_last_24h: deque[tuple[int, int]] = deque()
            hour_max_queue: deque[tuple[int, int]] = deque()

            counter_1h: Counter[str] = Counter()
            counter_24h: Counter[str] = Counter()
            counter_24h_new: Counter[str] = Counter()
            counter_7d_cards: Counter[str] = Counter()
            counter_7d_bins: Counter[str] = Counter()
            counter_7d_new: Counter[str] = Counter()
            counter_30d: Counter[str] = Counter()

            max_cards_1h = 0
            max_cards_24h = 0
            max_cards_7d = 0
            max_cards_30d = 0
            max_new_cards_24h = 0
            max_bin_diversity_7d = 0
            max_card_add_rate = 0.0
            max_cards_any_hour_24h = 0

            for current_time, card_token, pan_bin, new_flag in zip(times, card_tokens, bins, is_new, strict=False):
                while win_1h and current_time - win_1h[0][0] > one_hour:
                    _, old_card = win_1h.popleft()
                    _shrink_counter(counter_1h, old_card)

                while win_24h and current_time - win_24h[0][0] > one_day:
                    _, old_card, old_new_flag, _ = win_24h.popleft()
                    _shrink_counter(counter_24h, old_card)
                    if old_new_flag:
                        _shrink_counter(counter_24h_new, old_card)

                while win_7d and current_time - win_7d[0][0] > seven_days:
                    _, old_card, old_bin, old_new_flag = win_7d.popleft()
                    _shrink_counter(counter_7d_cards, old_card)
                    _shrink_counter(counter_7d_bins, old_bin)
                    if old_new_flag:
                        _shrink_counter(counter_7d_new, old_card)

                while win_30d and current_time - win_30d[0][0] > thirty_days:
                    _, old_card = win_30d.popleft()
                    _shrink_counter(counter_30d, old_card)

                while hour_counts_last_24h and current_time - hour_counts_last_24h[0][0] > one_day:
                    expired = hour_counts_last_24h.popleft()
                    if hour_max_queue and hour_max_queue[0] == expired:
                        hour_max_queue.popleft()

                win_1h.append((current_time, card_token))
                counter_1h[card_token] += 1

                win_24h.append((current_time, card_token, bool(new_flag), current_time))
                counter_24h[card_token] += 1
                if new_flag:
                    counter_24h_new[card_token] += 1

                win_7d.append((current_time, card_token, pan_bin, bool(new_flag)))
                counter_7d_cards[card_token] += 1
                counter_7d_bins[pan_bin] += 1
                if new_flag:
                    counter_7d_new[card_token] += 1

                win_30d.append((current_time, card_token))
                counter_30d[card_token] += 1

                cards_1h = len(counter_1h)
                cards_24h = len(counter_24h)
                cards_7d = len(counter_7d_cards)
                cards_30d = len(counter_30d)
                new_cards_24h = len(counter_24h_new)
                bin_diversity_7d = len(counter_7d_bins)
                card_add_rate = (
                    len(counter_7d_new) / cards_30d
                    if cards_30d
                    else 0.0
                )

                hour_point = (current_time, cards_1h)
                hour_counts_last_24h.append(hour_point)
                while hour_max_queue and hour_max_queue[-1][1] <= cards_1h:
                    hour_max_queue.pop()
                hour_max_queue.append(hour_point)

                max_cards_1h = max(max_cards_1h, cards_1h)
                max_cards_24h = max(max_cards_24h, cards_24h)
                max_cards_7d = max(max_cards_7d, cards_7d)
                max_cards_30d = max(max_cards_30d, cards_30d)
                max_new_cards_24h = max(max_new_cards_24h, new_cards_24h)
                max_bin_diversity_7d = max(max_bin_diversity_7d, bin_diversity_7d)
                max_card_add_rate = max(max_card_add_rate, card_add_rate)
                max_cards_any_hour_24h = max(max_cards_any_hour_24h, hour_max_queue[0][1])

            writer.writerow(
                {
                    "brand": next((brand for brand in brands if brand), ""),
                    "deviceId": device_id,
                    "firstSeenUtc": times[0],
                    "lastSeenUtc": times[-1],
                    "cards_per_device_1h": max_cards_1h,
                    "cards_per_device_24h": max_cards_24h,
                    "cards_per_device_7d": max_cards_7d,
                    "cards_per_device_30d": max_cards_30d,
                    "new_cards_entered_24h": max_new_cards_24h,
                    "card_bin_diversity": max_bin_diversity_7d,
                    "card_add_rate": round(max_card_add_rate, 6),
                    "max_cards_any_hour": max_cards_any_hour_24h,
                }
            )

    return output_path


def write_uc1_event_feature_matrix_csv(
    input_csv_path: str | Path,
    output_csv_path: str | Path,
) -> Path:
    """Write a causal UC1 event-level feature matrix for SML and rule validation."""
    source = Path(input_csv_path)
    output_path = Path(output_csv_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(
        source,
        usecols=[
            "brand",
            "account_id",
            "channel",
            "card_type",
            "cards_in_transaction",
            "nb_tickets",
            "nb_products",
            "device_id",
            "server_timestamp",
            "pan_first_six",
            "pan_last_four",
            "funding_source",
            "merchant_reference",
            "purchase_id",
            "total_value",
            "error_code",
        ],
        dtype="string",
    )
    df = df.dropna(subset=["device_id", "server_timestamp", "pan_first_six", "pan_last_four"])
    df["device_id"] = _clean_string(df["device_id"])
    df = df.loc[df["device_id"] != ""].copy()
    df["utcTime"] = pd.to_datetime(df["server_timestamp"], utc=True, errors="coerce").map(
        lambda value: pd.NA if pd.isna(value) else value.value // 1_000_000
    )
    df = df.dropna(subset=["utcTime"]).copy()
    df["utcTime"] = df["utcTime"].astype("int64")
    df["brand"] = _clean_string(df["brand"])
    df["account_id"] = _clean_string(df["account_id"])
    df["channel"] = _clean_string(df["channel"])
    df["card_type"] = _clean_string(df["card_type"])
    df["purchase_id"] = _clean_string(df["purchase_id"])
    df["funding_source"] = _clean_string(df["funding_source"])
    df["merchant_reference"] = _clean_string(df["merchant_reference"])
    df["pan_first_six"] = _clean_string(df["pan_first_six"]).str.zfill(6)
    df["pan_last_four"] = _clean_string(df["pan_last_four"]).str.zfill(4)
    df["card_token"] = df["pan_first_six"] + ":" + df["pan_last_four"]
    df["total_value"] = pd.to_numeric(df["total_value"], errors="coerce").fillna(0.0)
    df["cards_in_transaction"] = (
        pd.to_numeric(df["cards_in_transaction"], errors="coerce").fillna(0).astype("int64")
    )
    df["nb_tickets"] = (
        pd.to_numeric(df["nb_tickets"], errors="coerce").fillna(0).astype("int64")
    )
    df["nb_products"] = (
        pd.to_numeric(df["nb_products"], errors="coerce").fillna(0).astype("int64")
    )
    df["is_new_card"] = df["funding_source"].eq("New")
    df["is_decline"] = _clean_string(df["error_code"]) != ""
    df = df.sort_values(["device_id", "utcTime", "purchase_id"], kind="mergesort")

    ten_minutes = 10 * 60_000
    one_hour = 3_600_000
    one_day = 86_400_000
    seven_days = 7 * one_day
    thirty_days = 30 * one_day

    with output_path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=UC1_EVENT_FEATURE_COLUMNS)
        writer.writeheader()

        for device_id, group in df.groupby("device_id", sort=False):
            times = group["utcTime"].tolist()
            brands = group["brand"].tolist()
            account_ids = group["account_id"].tolist()
            channels = group["channel"].tolist()
            card_types = group["card_type"].tolist()
            cards_in_transaction = group["cards_in_transaction"].tolist()
            nb_tickets = group["nb_tickets"].tolist()
            nb_products = group["nb_products"].tolist()
            purchase_ids = group["purchase_id"].tolist()
            funding_sources = group["funding_source"].tolist()
            merchant_references = group["merchant_reference"].tolist()
            total_values = group["total_value"].tolist()
            card_tokens = group["card_token"].tolist()
            bins = group["pan_first_six"].tolist()
            is_new_cards = group["is_new_card"].tolist()
            is_declines = group["is_decline"].tolist()

            win_1h_cards: deque[tuple[int, str]] = deque()
            win_24h_cards: deque[tuple[int, str, bool, bool]] = deque()
            win_7d_cards: deque[tuple[int, str, str, bool]] = deque()
            win_30d_cards: deque[tuple[int, str]] = deque()
            win_30d_accounts: deque[tuple[int, str]] = deque()
            win_10m_new_cards: deque[tuple[int, str]] = deque()
            win_1h_new_cards: deque[tuple[int, str]] = deque()
            win_1h_failures: deque[tuple[int, bool]] = deque()
            win_24h_failures: deque[tuple[int, bool]] = deque()

            counter_1h_cards: Counter[str] = Counter()
            counter_24h_cards: Counter[str] = Counter()
            counter_24h_new_cards: Counter[str] = Counter()
            counter_7d_cards: Counter[str] = Counter()
            counter_7d_bins: Counter[str] = Counter()
            counter_7d_new_cards: Counter[str] = Counter()
            counter_30d_cards: Counter[str] = Counter()
            counter_30d_accounts: Counter[str] = Counter()
            counter_10m_new_cards: Counter[str] = Counter()
            counter_1h_new_cards: Counter[str] = Counter()

            failures_1h = 0
            failures_24h = 0
            events_24h = 0
            previous_new_card_time: int | None = None
            cumulative_unique_cards: set[str] = set()
            max_cards_any_hour = 0

            for (
                current_time,
                brand,
                account_id,
                channel,
                card_type,
                cards_in_txn,
                tickets_count,
                products_count,
                purchase_id,
                funding_source,
                merchant_reference,
                total_value,
                card_token,
                pan_bin,
                is_new_card,
                is_decline,
            ) in zip(
                times,
                brands,
                account_ids,
                channels,
                card_types,
                cards_in_transaction,
                nb_tickets,
                nb_products,
                purchase_ids,
                funding_sources,
                merchant_references,
                total_values,
                card_tokens,
                bins,
                is_new_cards,
                is_declines,
                strict=False,
            ):
                while win_1h_cards and current_time - win_1h_cards[0][0] > one_hour:
                    _, old_card = win_1h_cards.popleft()
                    _shrink_counter(counter_1h_cards, old_card)

                while win_24h_cards and current_time - win_24h_cards[0][0] > one_day:
                    _, old_card, old_new_card, old_decline = win_24h_cards.popleft()
                    _shrink_counter(counter_24h_cards, old_card)
                    if old_new_card:
                        _shrink_counter(counter_24h_new_cards, old_card)
                    if old_decline:
                        failures_24h -= 1
                    events_24h -= 1

                while win_7d_cards and current_time - win_7d_cards[0][0] > seven_days:
                    _, old_card, old_bin, old_new_card = win_7d_cards.popleft()
                    _shrink_counter(counter_7d_cards, old_card)
                    _shrink_counter(counter_7d_bins, old_bin)
                    if old_new_card:
                        _shrink_counter(counter_7d_new_cards, old_card)

                while win_30d_cards and current_time - win_30d_cards[0][0] > thirty_days:
                    _, old_card = win_30d_cards.popleft()
                    _shrink_counter(counter_30d_cards, old_card)

                while win_30d_accounts and current_time - win_30d_accounts[0][0] > thirty_days:
                    _, old_account = win_30d_accounts.popleft()
                    if old_account:
                        _shrink_counter(counter_30d_accounts, old_account)

                while win_10m_new_cards and current_time - win_10m_new_cards[0][0] > ten_minutes:
                    _, old_card = win_10m_new_cards.popleft()
                    _shrink_counter(counter_10m_new_cards, old_card)

                while win_1h_new_cards and current_time - win_1h_new_cards[0][0] > one_hour:
                    _, old_card = win_1h_new_cards.popleft()
                    _shrink_counter(counter_1h_new_cards, old_card)

                while win_1h_failures and current_time - win_1h_failures[0][0] > one_hour:
                    _, old_decline = win_1h_failures.popleft()
                    if old_decline:
                        failures_1h -= 1

                while win_24h_failures and current_time - win_24h_failures[0][0] > one_day:
                    _, old_decline = win_24h_failures.popleft()
                    if old_decline:
                        pass

                win_1h_cards.append((current_time, card_token))
                counter_1h_cards[card_token] += 1

                win_24h_cards.append((current_time, card_token, bool(is_new_card), bool(is_decline)))
                counter_24h_cards[card_token] += 1
                if is_new_card:
                    counter_24h_new_cards[card_token] += 1
                if is_decline:
                    failures_24h += 1
                events_24h += 1

                win_7d_cards.append((current_time, card_token, pan_bin, bool(is_new_card)))
                counter_7d_cards[card_token] += 1
                counter_7d_bins[pan_bin] += 1
                if is_new_card:
                    counter_7d_new_cards[card_token] += 1

                win_30d_cards.append((current_time, card_token))
                counter_30d_cards[card_token] += 1

                win_30d_accounts.append((current_time, account_id))
                if account_id:
                    counter_30d_accounts[account_id] += 1

                if is_new_card:
                    win_10m_new_cards.append((current_time, card_token))
                    counter_10m_new_cards[card_token] += 1
                    win_1h_new_cards.append((current_time, card_token))
                    counter_1h_new_cards[card_token] += 1

                win_1h_failures.append((current_time, bool(is_decline)))
                if is_decline:
                    failures_1h += 1

                win_24h_failures.append((current_time, bool(is_decline)))

                seconds_since_prev_new_card = 0.0
                if is_new_card and previous_new_card_time is not None:
                    seconds_since_prev_new_card = (
                        current_time - previous_new_card_time
                    ) / 1000.0
                elif not is_new_card:
                    seconds_since_prev_new_card = (
                        (current_time - previous_new_card_time) / 1000.0
                        if previous_new_card_time is not None
                        else 0.0
                    )
                if is_new_card:
                    previous_new_card_time = current_time

                cards_1h = len(counter_1h_cards)
                cards_24h = len(counter_24h_cards)
                cards_7d = len(counter_7d_cards)
                cards_30d = len(counter_30d_cards)
                cumulative_unique_cards.add(card_token)
                unique_new_cards_10m = len(counter_10m_new_cards)
                unique_new_cards_1h = len(counter_1h_new_cards)
                unique_new_cards_24h = len(counter_24h_new_cards)
                new_cards_10m = len(counter_10m_new_cards)
                new_cards_24h = len(counter_24h_new_cards)
                card_bin_diversity_7d = len(counter_7d_bins)
                card_add_rate = (
                    len(counter_7d_new_cards) / cards_30d if cards_30d else 0.0
                )
                decline_rate_24h = failures_24h / events_24h if events_24h else 0.0
                inter_arrival_rate = (
                    3600.0 / seconds_since_prev_new_card
                    if seconds_since_prev_new_card > 0
                    else 0.0
                )
                max_cards_any_hour = max(max_cards_any_hour, cards_1h)
                normalized_channel = channel.lower()
                normalized_card_type = card_type.lower()

                writer.writerow(
                    {
                        "eventType": "retail_ticket_purchase",
                        "brand": brand,
                        "accountId": account_id,
                        "purchaseId": purchase_id,
                        "deviceId": device_id,
                        "utcTime": current_time,
                        "fundingSource": funding_source,
                        "merchantReference": merchant_reference,
                        "totalValue": round(float(total_value), 2),
                        "cardTokenUc1": card_token,
                        "isNewCardEvent": int(bool(is_new_card)),
                        "isDeclineEvent": int(bool(is_decline)),
                        "cards_per_device_1h": cards_1h,
                        "cards_per_device_24h": cards_24h,
                        "cards_per_device_7d": cards_7d,
                        "cards_per_device_30d": cards_30d,
                        "unique_new_cards_10m": unique_new_cards_10m,
                        "unique_new_cards_1h": unique_new_cards_1h,
                        "unique_new_cards_24h": unique_new_cards_24h,
                        "new_cards_entered_10m": new_cards_10m,
                        "new_cards_entered_24h": new_cards_24h,
                        "inter_arrival_rate": round(inter_arrival_rate, 6),
                        "cardsInTransaction": int(cards_in_txn),
                        "nbTickets": int(tickets_count),
                        "nbProducts": int(products_count),
                        "rolling_decline_count": failures_24h,
                        "cumulative_unique_cards": len(cumulative_unique_cards),
                        "unique_accounts_30d": len(counter_30d_accounts),
                        "decline_ratio": round(decline_rate_24h, 6),
                        "card_bin_diversity_7d": card_bin_diversity_7d,
                        "card_bin_diversity": card_bin_diversity_7d,
                        "card_add_rate": round(card_add_rate, 6),
                        "max_cards_any_hour": max_cards_any_hour,
                        "card_type_Visa": int(normalized_card_type == "visa"),
                        "card_type_MasterCard": int(normalized_card_type == "mastercard"),
                        "card_type_Amex": int(normalized_card_type == "amex"),
                        "channel_web": int("web" in normalized_channel),
                        "channel_app": int(
                            normalized_channel in {"mobile", "app", "mobileapp"}
                        ),
                        "channel_pos": int(
                            normalized_channel in {"pos", "pointofsale", "terminal"}
                        ),
                        "failed_txns_device_1h": failures_1h,
                        "failed_txns_device_24h": failures_24h,
                        "decline_rate_24h": round(decline_rate_24h, 6),
                        "seconds_since_prev_new_card": round(seconds_since_prev_new_card, 3),
                        # Company Pattern alignment is driven by causal new-card windows.
                        "pattern_cards_per_device_low": int(unique_new_cards_1h >= 3),
                        "pattern_cards_per_device_high": int(unique_new_cards_24h >= 4),
                    }
                )

    return output_path


def write_uc3_feature_matrix_csv(input_csv_path: str | Path, output_csv_path: str | Path) -> Path:
    """Write a richer causal UC3 event-level ZIP-velocity feature matrix for SML."""
    source = Path(input_csv_path)
    output_path = Path(output_csv_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(
        source,
        usecols=[
            "brand",
            "account_id",
            "channel",
            "card_type",
            "purchase_id",
            "device_id",
            "server_timestamp",
            "pan_first_six",
            "pan_last_four",
            "zip_code",
            "error_code",
            "funding_source",
            "merchant_reference",
            "total_value",
        ],
        dtype="string",
    )
    df = df.dropna(subset=["device_id", "server_timestamp", "pan_first_six", "pan_last_four"])
    df["device_id"] = _clean_string(df["device_id"])
    df = df.loc[df["device_id"] != ""].copy()
    df["utcTime"] = pd.to_datetime(df["server_timestamp"], utc=True, errors="coerce").map(
        lambda value: pd.NA if pd.isna(value) else value.value // 1_000_000
    )
    df = df.dropna(subset=["utcTime"]).copy()
    df["utcTime"] = df["utcTime"].astype("int64")
    df["brand"] = _clean_string(df["brand"])
    df["account_id"] = _clean_string(df["account_id"])
    df["channel"] = _clean_string(df["channel"])
    df["card_type"] = _clean_string(df["card_type"])
    df["purchase_id"] = _clean_string(df["purchase_id"])
    df["funding_source"] = _clean_string(df["funding_source"])
    df["merchant_reference"] = _clean_string(df["merchant_reference"])
    df["pan_first_six"] = _clean_string(df["pan_first_six"]).str.zfill(6)
    df["pan_last_four"] = _clean_string(df["pan_last_four"]).str.zfill(4)
    df["zip_code"] = _clean_string(df["zip_code"])
    df["card_token"] = df["pan_first_six"] + ":" + df["pan_last_four"]
    df["total_value"] = pd.to_numeric(df["total_value"], errors="coerce").fillna(0.0)
    df["is_failed"] = _clean_string(df["error_code"]) != ""
    df["is_new_card"] = df["funding_source"].eq("New")
    df = df.sort_values(["device_id", "utcTime", "purchase_id"], kind="mergesort")

    ten_minutes = 10 * 60_000
    one_hour = 3_600_000
    twelve_hours = 12 * one_hour
    one_day = 86_400_000
    seven_days = 7 * one_day
    thirty_days = 30 * one_day

    with output_path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=UC3_EVENT_FEATURE_COLUMNS)
        writer.writeheader()

        for device_id, group in df.groupby("device_id", sort=False):
            times = group["utcTime"].tolist()
            brands = group["brand"].tolist()
            account_ids = group["account_id"].tolist()
            channels = group["channel"].tolist()
            card_types = group["card_type"].tolist()
            purchase_ids = group["purchase_id"].tolist()
            funding_sources = group["funding_source"].tolist()
            merchant_references = group["merchant_reference"].tolist()
            total_values = group["total_value"].tolist()
            zips = group["zip_code"].tolist()
            cards = group["card_token"].tolist()
            failed = group["is_failed"].tolist()
            is_new = group["is_new_card"].tolist()

            win_zips_10m: deque[tuple[int, str]] = deque()
            win_zips_1h: deque[tuple[int, str]] = deque()
            win_zips_12h: deque[tuple[int, str]] = deque()
            win_zips_24h: deque[tuple[int, str]] = deque()
            win_zips_7d: deque[tuple[int, str]] = deque()
            win_cards_1h: deque[tuple[int, str, str]] = deque()
            win_cards_24h: deque[tuple[int, str, str, str, str]] = deque()
            win_cards_30d: deque[tuple[int, str]] = deque()
            win_accounts_1h: deque[tuple[int, str]] = deque()
            win_accounts_24h: deque[tuple[int, str]] = deque()
            win_accounts_30d: deque[tuple[int, str]] = deque()
            win_fail_1h: deque[tuple[int, bool]] = deque()
            win_fail_24h: deque[tuple[int, bool, bool]] = deque()
            win_new_cards_10m: deque[tuple[int, str]] = deque()
            win_new_cards_24h: deque[tuple[int, str]] = deque()
            win_new_cards_7d: deque[tuple[int, str]] = deque()
            win_zip_changes_10m: deque[int] = deque()
            win_zip_changes_24h: deque[int] = deque()
            hour_points_last_24h: deque[tuple[int, int]] = deque()
            hour_max_queue: deque[tuple[int, int]] = deque()

            zips_10m: Counter[str] = Counter()
            zips_1h: Counter[str] = Counter()
            zips_12h: Counter[str] = Counter()
            zips_24h: Counter[str] = Counter()
            zips_7d: Counter[str] = Counter()
            cards_1h: Counter[str] = Counter()
            cards_24h: Counter[str] = Counter()
            cards_30d: Counter[str] = Counter()
            accounts_1h: Counter[str] = Counter()
            accounts_24h: Counter[str] = Counter()
            accounts_30d: Counter[str] = Counter()
            new_cards_10m: Counter[str] = Counter()
            new_cards_24h: Counter[str] = Counter()
            new_cards_7d: Counter[str] = Counter()

            fail_1h = 0
            fail_24h = 0
            events_24h = 0
            new_attempts_24h = 0
            new_failed_24h = 0
            card_zip_counts_1h: dict[str, Counter[str]] = {}
            card_zip_counts_24h: dict[str, Counter[str]] = {}
            account_zip_counts_24h: dict[str, Counter[str]] = {}
            zip_card_counts_24h: dict[str, Counter[str]] = {}
            merchant_zip_counts_24h: dict[str, Counter[str]] = {}
            merchant_account_counts_24h: dict[str, Counter[str]] = {}
            cumulative_unique_zips: set[str] = set()
            previous_event_time: int | None = None
            previous_zip: str | None = None
            previous_zip_change_time: int | None = None
            max_unique_zips_any_hour = 0

            for (
                current_time,
                brand,
                account_id,
                channel,
                card_type,
                purchase_id,
                funding_source,
                merchant_reference,
                total_value,
                zip_code,
                card_token,
                is_failed,
                new_flag,
            ) in zip(
                times,
                brands,
                account_ids,
                channels,
                card_types,
                purchase_ids,
                funding_sources,
                merchant_references,
                total_values,
                zips,
                cards,
                failed,
                is_new,
                strict=False,
            ):
                while win_zips_10m and current_time - win_zips_10m[0][0] > ten_minutes:
                    _, old_zip = win_zips_10m.popleft()
                    if old_zip:
                        _shrink_counter(zips_10m, old_zip)

                while win_zips_1h and current_time - win_zips_1h[0][0] > one_hour:
                    _, old_zip = win_zips_1h.popleft()
                    if old_zip:
                        _shrink_counter(zips_1h, old_zip)

                while win_zips_12h and current_time - win_zips_12h[0][0] > twelve_hours:
                    _, old_zip = win_zips_12h.popleft()
                    if old_zip:
                        _shrink_counter(zips_12h, old_zip)

                while win_zips_24h and current_time - win_zips_24h[0][0] > one_day:
                    _, old_zip = win_zips_24h.popleft()
                    if old_zip:
                        _shrink_counter(zips_24h, old_zip)

                while win_zips_7d and current_time - win_zips_7d[0][0] > seven_days:
                    _, old_zip = win_zips_7d.popleft()
                    if old_zip:
                        _shrink_counter(zips_7d, old_zip)

                while win_cards_1h and current_time - win_cards_1h[0][0] > one_hour:
                    _, old_card, old_zip = win_cards_1h.popleft()
                    _shrink_counter(cards_1h, old_card)
                    if old_zip:
                        card_counter_1h = card_zip_counts_1h.get(old_card)
                        if card_counter_1h is not None:
                            _shrink_counter(card_counter_1h, old_zip)
                            if not card_counter_1h:
                                del card_zip_counts_1h[old_card]

                while win_cards_24h and current_time - win_cards_24h[0][0] > one_day:
                    _, old_card, old_zip, old_account, old_merchant = win_cards_24h.popleft()
                    _shrink_counter(cards_24h, old_card)
                    if old_zip:
                        card_counter_24h = card_zip_counts_24h.get(old_card)
                        if card_counter_24h is not None:
                            _shrink_counter(card_counter_24h, old_zip)
                            if not card_counter_24h:
                                del card_zip_counts_24h[old_card]
                        zip_counter = zip_card_counts_24h.get(old_zip)
                        if zip_counter is not None:
                            _shrink_counter(zip_counter, old_card)
                            if not zip_counter:
                                del zip_card_counts_24h[old_zip]
                    if old_account and old_zip:
                        account_counter = account_zip_counts_24h.get(old_account)
                        if account_counter is not None:
                            _shrink_counter(account_counter, old_zip)
                            if not account_counter:
                                del account_zip_counts_24h[old_account]
                    if old_merchant and old_zip:
                        merchant_zip_counter = merchant_zip_counts_24h.get(old_merchant)
                        if merchant_zip_counter is not None:
                            _shrink_counter(merchant_zip_counter, old_zip)
                            if not merchant_zip_counter:
                                del merchant_zip_counts_24h[old_merchant]
                    if old_merchant and old_account:
                        merchant_account_counter = merchant_account_counts_24h.get(old_merchant)
                        if merchant_account_counter is not None:
                            _shrink_counter(merchant_account_counter, old_account)
                            if not merchant_account_counter:
                                del merchant_account_counts_24h[old_merchant]

                while win_cards_30d and current_time - win_cards_30d[0][0] > thirty_days:
                    _, old_card = win_cards_30d.popleft()
                    _shrink_counter(cards_30d, old_card)

                while win_accounts_1h and current_time - win_accounts_1h[0][0] > one_hour:
                    _, old_account = win_accounts_1h.popleft()
                    if old_account:
                        _shrink_counter(accounts_1h, old_account)

                while win_accounts_24h and current_time - win_accounts_24h[0][0] > one_day:
                    _, old_account = win_accounts_24h.popleft()
                    if old_account:
                        _shrink_counter(accounts_24h, old_account)

                while win_accounts_30d and current_time - win_accounts_30d[0][0] > thirty_days:
                    _, old_account = win_accounts_30d.popleft()
                    if old_account:
                        _shrink_counter(accounts_30d, old_account)

                while win_fail_1h and current_time - win_fail_1h[0][0] > one_hour:
                    _, old_failed = win_fail_1h.popleft()
                    if old_failed:
                        fail_1h -= 1

                while win_fail_24h and current_time - win_fail_24h[0][0] > one_day:
                    _, old_failed, old_new = win_fail_24h.popleft()
                    if old_failed:
                        fail_24h -= 1
                    if old_new:
                        new_attempts_24h -= 1
                        if old_failed:
                            new_failed_24h -= 1
                    events_24h -= 1

                while win_new_cards_10m and current_time - win_new_cards_10m[0][0] > ten_minutes:
                    _, old_card = win_new_cards_10m.popleft()
                    _shrink_counter(new_cards_10m, old_card)

                while win_new_cards_24h and current_time - win_new_cards_24h[0][0] > one_day:
                    _, old_card = win_new_cards_24h.popleft()
                    _shrink_counter(new_cards_24h, old_card)

                while win_new_cards_7d and current_time - win_new_cards_7d[0][0] > seven_days:
                    _, old_card = win_new_cards_7d.popleft()
                    _shrink_counter(new_cards_7d, old_card)

                while win_zip_changes_10m and current_time - win_zip_changes_10m[0] > ten_minutes:
                    win_zip_changes_10m.popleft()

                while win_zip_changes_24h and current_time - win_zip_changes_24h[0] > one_day:
                    win_zip_changes_24h.popleft()

                while hour_points_last_24h and current_time - hour_points_last_24h[0][0] > one_day:
                    expired = hour_points_last_24h.popleft()
                    if hour_max_queue and hour_max_queue[0] == expired:
                        hour_max_queue.popleft()

                win_zips_10m.append((current_time, zip_code))
                win_zips_1h.append((current_time, zip_code))
                win_zips_12h.append((current_time, zip_code))
                win_zips_24h.append((current_time, zip_code))
                win_zips_7d.append((current_time, zip_code))
                if zip_code:
                    zips_10m[zip_code] += 1
                    zips_1h[zip_code] += 1
                    zips_12h[zip_code] += 1
                    zips_24h[zip_code] += 1
                    zips_7d[zip_code] += 1
                    cumulative_unique_zips.add(zip_code)

                win_cards_1h.append((current_time, card_token, zip_code))
                cards_1h[card_token] += 1
                win_cards_24h.append(
                    (current_time, card_token, zip_code, account_id, merchant_reference)
                )
                cards_24h[card_token] += 1
                win_cards_30d.append((current_time, card_token))
                cards_30d[card_token] += 1

                if zip_code:
                    card_zip_counts_1h.setdefault(card_token, Counter())[zip_code] += 1
                    card_zip_counts_24h.setdefault(card_token, Counter())[zip_code] += 1
                    zip_card_counts_24h.setdefault(zip_code, Counter())[card_token] += 1

                win_accounts_1h.append((current_time, account_id))
                if account_id:
                    accounts_1h[account_id] += 1
                win_accounts_24h.append((current_time, account_id))
                if account_id:
                    accounts_24h[account_id] += 1
                win_accounts_30d.append((current_time, account_id))
                if account_id:
                    accounts_30d[account_id] += 1

                if account_id and zip_code:
                    account_zip_counts_24h.setdefault(account_id, Counter())[zip_code] += 1
                if merchant_reference and zip_code:
                    merchant_zip_counts_24h.setdefault(merchant_reference, Counter())[zip_code] += 1
                if merchant_reference and account_id:
                    merchant_account_counts_24h.setdefault(merchant_reference, Counter())[account_id] += 1

                win_fail_1h.append((current_time, bool(is_failed)))
                if is_failed:
                    fail_1h += 1

                win_fail_24h.append((current_time, bool(is_failed), bool(new_flag)))
                if is_failed:
                    fail_24h += 1
                if new_flag:
                    new_attempts_24h += 1
                    if is_failed:
                        new_failed_24h += 1
                events_24h += 1

                if new_flag:
                    win_new_cards_10m.append((current_time, card_token))
                    new_cards_10m[card_token] += 1
                    win_new_cards_24h.append((current_time, card_token))
                    new_cards_24h[card_token] += 1
                    win_new_cards_7d.append((current_time, card_token))
                    new_cards_7d[card_token] += 1

                seconds_since_prev_zip_change = 0.0
                if zip_code:
                    if previous_zip is None:
                        previous_zip = zip_code
                        previous_zip_change_time = current_time
                    elif zip_code != previous_zip:
                        seconds_since_prev_zip_change = (
                            (current_time - previous_zip_change_time) / 1000.0
                            if previous_zip_change_time is not None
                            else 0.0
                        )
                        win_zip_changes_10m.append(current_time)
                        win_zip_changes_24h.append(current_time)
                        previous_zip = zip_code
                        previous_zip_change_time = current_time
                    elif previous_zip_change_time is not None:
                        seconds_since_prev_zip_change = (
                            current_time - previous_zip_change_time
                        ) / 1000.0

                unique_zips_device_1h = len(zips_1h)
                hour_point = (current_time, unique_zips_device_1h)
                hour_points_last_24h.append(hour_point)
                while hour_max_queue and hour_max_queue[-1][1] <= unique_zips_device_1h:
                    hour_max_queue.pop()
                hour_max_queue.append(hour_point)
                max_unique_zips_any_hour = max(max_unique_zips_any_hour, hour_max_queue[0][1])

                unique_zips_device_10m = len(zips_10m)
                unique_zips_device_12h = len(zips_12h)
                unique_zips_device_24h = len(zips_24h)
                unique_zips_device_7d = len(zips_7d)
                unique_cards_device_1h = len(cards_1h)
                unique_cards_device_24h = len(cards_24h)
                unique_cards_device_30d = len(cards_30d)
                unique_accounts_1h = len(accounts_1h)
                unique_accounts_24h = len(accounts_24h)
                unique_accounts_30d = len(accounts_30d)
                new_cards_device_10m = len(new_cards_10m)
                new_cards_device_24h = len(new_cards_24h)
                card_add_rate_7d = len(new_cards_7d) / unique_cards_device_30d if unique_cards_device_30d else 0.0
                unique_zips_card_1h = len(card_zip_counts_1h.get(card_token, Counter()))
                unique_zips_card_24h = len(card_zip_counts_24h.get(card_token, Counter()))
                zip_change_count_10m = len(win_zip_changes_10m)
                zip_change_count_24h = len(win_zip_changes_24h)
                zip_velocity_10m = unique_zips_device_10m / 10.0
                zip_velocity_1h = unique_zips_device_1h / 60.0
                decline_rate_24h = fail_24h / events_24h if events_24h else 0.0
                fail_then_success_flag = int((not is_failed) and fail_1h >= 3)
                same_card_multi_zip_24h = int(unique_zips_card_24h >= 2)
                same_account_multi_zip_24h = int(
                    len(account_zip_counts_24h.get(account_id, Counter())) >= 2 if account_id else 0
                )
                new_card_fail_ratio_24h = new_failed_24h / new_attempts_24h if new_attempts_24h else 0.0
                unique_cards_per_zip_24h = len(zip_card_counts_24h.get(zip_code, Counter()))
                merchant_zip_diversity_24h = len(merchant_zip_counts_24h.get(merchant_reference, Counter()))
                merchant_account_diversity_24h = len(
                    merchant_account_counts_24h.get(merchant_reference, Counter())
                )

                seconds_since_prev_event = (
                    (current_time - previous_event_time) / 1000.0 if previous_event_time is not None else 0.0
                )
                previous_event_time = current_time

                normalized_channel = channel.lower()
                normalized_card_type = card_type.lower()

                writer.writerow(
                    {
                        "eventType": "retail_ticket_purchase",
                        "brand": brand,
                        "accountId": account_id,
                        "purchaseId": purchase_id,
                        "deviceId": device_id,
                        "utcTime": current_time,
                        "fundingSource": funding_source,
                        "merchantReference": merchant_reference,
                        "totalValue": round(float(total_value), 2),
                        "zipCode": zip_code,
                        "cardTokenUc3": card_token,
                        "isNewCardEvent": int(bool(new_flag)),
                        "isDeclineEvent": int(bool(is_failed)),
                        "unique_zips_device_10m": unique_zips_device_10m,
                        "unique_zips_device_1h": unique_zips_device_1h,
                        "unique_zips_device_12h": unique_zips_device_12h,
                        "unique_zips_device_24h": unique_zips_device_24h,
                        "unique_zips_device_7d": unique_zips_device_7d,
                        "cumulative_unique_zips": len(cumulative_unique_zips),
                        "unique_cards_device_1h": unique_cards_device_1h,
                        "unique_cards_device_24h": unique_cards_device_24h,
                        "unique_cards_device_30d": unique_cards_device_30d,
                        "unique_accounts_1h": unique_accounts_1h,
                        "unique_accounts_24h": unique_accounts_24h,
                        "unique_accounts_30d": unique_accounts_30d,
                        "new_cards_device_10m": new_cards_device_10m,
                        "new_cards_device_24h": new_cards_device_24h,
                        "card_add_rate_7d": round(card_add_rate_7d, 6),
                        "unique_zips_card_1h": unique_zips_card_1h,
                        "unique_zips_card_24h": unique_zips_card_24h,
                        "zip_change_count_10m": zip_change_count_10m,
                        "zip_change_count_24h": zip_change_count_24h,
                        "zip_velocity_10m": round(zip_velocity_10m, 6),
                        "zip_velocity_1h": round(zip_velocity_1h, 6),
                        "failed_txns_device_1h": fail_1h,
                        "failed_txns_device_24h": fail_24h,
                        "decline_rate_24h": round(decline_rate_24h, 6),
                        "rolling_decline_count": fail_24h,
                        "fail_then_success_flag": fail_then_success_flag,
                        "same_card_multi_zip_24h": same_card_multi_zip_24h,
                        "same_account_multi_zip_24h": same_account_multi_zip_24h,
                        "new_card_fail_ratio_24h": round(new_card_fail_ratio_24h, 6),
                        "unique_cards_per_zip_24h": unique_cards_per_zip_24h,
                        "merchant_zip_diversity_24h": merchant_zip_diversity_24h,
                        "merchant_account_diversity_24h": merchant_account_diversity_24h,
                        "seconds_since_prev_zip_change": round(seconds_since_prev_zip_change, 3),
                        "seconds_since_prev_event": round(seconds_since_prev_event, 3),
                        "max_unique_zips_any_hour": max_unique_zips_any_hour,
                        "card_type_Visa": int(normalized_card_type == "visa"),
                        "card_type_MasterCard": int(normalized_card_type == "mastercard"),
                        "card_type_Amex": int(normalized_card_type == "amex"),
                        "channel_web": int("web" in normalized_channel),
                        "channel_app": int(normalized_channel in {"mobile", "app", "mobileapp"}),
                        "channel_pos": int(normalized_channel in {"pos", "pointofsale", "terminal"}),
                        "pattern_zip_velocity_low": int(unique_zips_device_10m >= 6),
                        "pattern_zip_velocity_high": int(unique_zips_device_10m >= 8),
                    }
                )

    return output_path


def write_uc4_feature_matrix_csv(
    input_csv_path: str | Path,
    output_csv_path: str | Path,
    uc1_feature_matrix_csv_path: str | Path | None = None,
) -> Path:
    """Write a production-grade UC4 card-level behavioral feature matrix."""
    source = Path(input_csv_path)
    output_path = Path(output_csv_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    flagged_devices: set[str] = set()
    if uc1_feature_matrix_csv_path is not None and Path(uc1_feature_matrix_csv_path).exists():
        uc1_df = pd.read_csv(
            uc1_feature_matrix_csv_path,
            usecols=["deviceId", "cards_per_device_1h", "cards_per_device_24h"],
        )
        flagged_devices = set(
            uc1_df.loc[
                (uc1_df["cards_per_device_1h"] >= 3) | (uc1_df["cards_per_device_24h"] >= 4),
                "deviceId",
            ].astype(str)
        )

    df = pd.read_csv(
        source,
        usecols=[
            "brand",
            "account_id",
            "device_id",
            "server_timestamp",
            "pan_first_six",
            "pan_last_four",
            "zip_code",
            "funding_source",
            "total_value",
            "error_code",
        ],
        dtype="string",
    )
    df = df.dropna(subset=["device_id", "server_timestamp", "pan_first_six", "pan_last_four", "zip_code"])
    df["device_id"] = df["device_id"].str.strip()
    df["zip_code"] = df["zip_code"].str.strip()
    df = df.loc[(df["device_id"] != "") & (df["zip_code"] != "")].copy()
    df["utcTime"] = pd.to_datetime(df["server_timestamp"], utc=True, errors="coerce").map(
        lambda value: pd.NA if pd.isna(value) else value.value // 1_000_000
    )
    df = df.dropna(subset=["utcTime"]).copy()
    df["utcTime"] = df["utcTime"].astype("int64")
    df["pan_first_six"] = df["pan_first_six"].str.strip().str.zfill(6)
    df["pan_last_four"] = df["pan_last_four"].str.strip().str.zfill(4)
    df["funding_source"] = _clean_string(df["funding_source"])
    df["brand"] = _clean_string(df["brand"])
    df["account_id"] = _clean_string(df["account_id"])
    df["error_code"] = _clean_string(df["error_code"])
    df["total_value_num"] = pd.to_numeric(df["total_value"], errors="coerce").fillna(0.0)
    df["is_declined"] = df["error_code"] != ""
    df["card_token_uc4"] = df["pan_first_six"] + ":" + df["pan_last_four"]
    df = df.sort_values(["card_token_uc4", "utcTime"], kind="mergesort")

    one_day = 86_400_000
    seven_days = 7 * one_day
    thirty_days = 30 * one_day
    one_hour = 3_600_000

    with output_path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=UC4_ENGINEERED_FEATURE_COLUMNS)
        writer.writeheader()

        for card_token, group in df.groupby("card_token_uc4", sort=False):
            times = group["utcTime"].tolist()
            brands = group["brand"].tolist()
            device_ids = group["device_id"].tolist()
            accounts = group["account_id"].tolist()
            zip_codes = group["zip_code"].tolist()
            funding_sources = group["funding_source"].tolist()
            amounts = group["total_value_num"].tolist()
            declined_flags = group["is_declined"].tolist()

            win_1h: deque[tuple[int, str]] = deque()
            win_24h: deque[tuple[int, str, str, str, bool]] = deque()
            win_7d: deque[tuple[int, str, str, str]] = deque()
            win_30d: deque[tuple[int, str, str, str]] = deque()

            devices_1h: Counter[str] = Counter()
            devices_24h: Counter[str] = Counter()
            accounts_24h: Counter[str] = Counter()
            declined_24h: deque[tuple[int, bool]] = deque()
            devices_7d: Counter[str] = Counter()
            accounts_7d: Counter[str] = Counter()
            zips_7d: Counter[str] = Counter()
            devices_30d: Counter[str] = Counter()
            accounts_30d: Counter[str] = Counter()
            zips_24h: Counter[str] = Counter()
            funding_sources_30d: Counter[str] = Counter()
            seen_devices_ever: set[str] = set()
            seen_accounts_ever: set[str] = set()
            devices_added_last_7d: deque[tuple[int, str]] = deque()
            accounts_added_last_30d: deque[tuple[int, str]] = deque()
            new_devices_7d: Counter[str] = Counter()
            new_accounts_30d: Counter[str] = Counter()

            max_txn_count_24h = 0
            max_txn_count_7d = 0
            max_devices_24h = 0
            max_devices_7d = 0
            max_devices_30d = 0
            max_accounts_24h = 0
            max_accounts_7d = 0
            max_accounts_30d = 0
            max_zips_24h = 0
            max_zips_7d = 0
            max_funding_sources_30d = 0
            max_declined_txns_24h = 0
            max_decline_rate_24h = 0.0
            max_new_devices_7d = 0
            max_simultaneous_devices_1h = 0
            max_account_add_rate_30d = 0.0
            card_on_flagged_device = 0
            prev_device_id = ""
            prev_account_id = ""
            prev_zip_code = ""
            min_seconds_since_prev_device_change: float | None = None
            min_seconds_since_prev_account_change: float | None = None
            min_seconds_since_prev_zip_change: float | None = None
            declined_count_24h = 0

            for current_time, device_id, account_id, zip_code, funding_source, amount_value, is_declined in zip(
                times,
                device_ids,
                accounts,
                zip_codes,
                funding_sources,
                amounts,
                declined_flags,
                strict=False,
            ):
                while win_1h and current_time - win_1h[0][0] > one_hour:
                    _, old_device = win_1h.popleft()
                    _shrink_counter(devices_1h, old_device)

                while win_24h and current_time - win_24h[0][0] > one_day:
                    _, old_device, old_account, old_zip, _ = win_24h.popleft()
                    _shrink_counter(devices_24h, old_device)
                    if old_account:
                        _shrink_counter(accounts_24h, old_account)
                    if old_zip:
                        _shrink_counter(zips_24h, old_zip)

                while declined_24h and current_time - declined_24h[0][0] > one_day:
                    _, old_is_declined = declined_24h.popleft()
                    declined_count_24h -= int(old_is_declined)

                while win_7d and current_time - win_7d[0][0] > seven_days:
                    _, old_device, old_account, old_zip = win_7d.popleft()
                    _shrink_counter(devices_7d, old_device)
                    if old_account:
                        _shrink_counter(accounts_7d, old_account)
                    if old_zip:
                        _shrink_counter(zips_7d, old_zip)

                while win_30d and current_time - win_30d[0][0] > thirty_days:
                    _, old_device, old_account, old_funding_source = win_30d.popleft()
                    _shrink_counter(devices_30d, old_device)
                    if old_account:
                        _shrink_counter(accounts_30d, old_account)
                    if old_funding_source:
                        _shrink_counter(funding_sources_30d, old_funding_source)

                while devices_added_last_7d and current_time - devices_added_last_7d[0][0] > seven_days:
                    _, old_device = devices_added_last_7d.popleft()
                    _shrink_counter(new_devices_7d, old_device)

                while accounts_added_last_30d and current_time - accounts_added_last_30d[0][0] > thirty_days:
                    _, old_account = accounts_added_last_30d.popleft()
                    _shrink_counter(new_accounts_30d, old_account)

                win_1h.append((current_time, device_id))
                devices_1h[device_id] += 1

                win_24h.append((current_time, device_id, account_id, zip_code, is_declined))
                devices_24h[device_id] += 1
                if account_id:
                    accounts_24h[account_id] += 1
                if zip_code:
                    zips_24h[zip_code] += 1
                declined_24h.append((current_time, is_declined))
                declined_count_24h += int(is_declined)

                win_7d.append((current_time, device_id, account_id, zip_code))
                devices_7d[device_id] += 1
                if account_id:
                    accounts_7d[account_id] += 1
                if zip_code:
                    zips_7d[zip_code] += 1

                win_30d.append((current_time, device_id, account_id, funding_source))
                devices_30d[device_id] += 1
                if account_id:
                    accounts_30d[account_id] += 1
                if funding_source:
                    funding_sources_30d[funding_source] += 1

                if device_id not in seen_devices_ever:
                    seen_devices_ever.add(device_id)
                    devices_added_last_7d.append((current_time, device_id))
                    new_devices_7d[device_id] += 1

                if account_id and account_id not in seen_accounts_ever:
                    seen_accounts_ever.add(account_id)
                    accounts_added_last_30d.append((current_time, account_id))
                    new_accounts_30d[account_id] += 1

                if device_id in flagged_devices:
                    card_on_flagged_device = 1

                max_txn_count_24h = max(max_txn_count_24h, len(win_24h))
                max_txn_count_7d = max(max_txn_count_7d, len(win_7d))
                max_devices_24h = max(max_devices_24h, len(devices_24h))
                max_devices_7d = max(max_devices_7d, len(devices_7d))
                max_devices_30d = max(max_devices_30d, len(devices_30d))
                max_accounts_24h = max(max_accounts_24h, len(accounts_24h))
                max_accounts_7d = max(max_accounts_7d, len(accounts_7d))
                max_accounts_30d = max(max_accounts_30d, len(accounts_30d))
                max_zips_24h = max(max_zips_24h, len(zips_24h))
                max_zips_7d = max(max_zips_7d, len(zips_7d))
                max_funding_sources_30d = max(max_funding_sources_30d, len(funding_sources_30d))
                max_declined_txns_24h = max(max_declined_txns_24h, declined_count_24h)
                max_decline_rate_24h = max(
                    max_decline_rate_24h,
                    (declined_count_24h / len(win_24h)) if win_24h else 0.0,
                )
                max_new_devices_7d = max(max_new_devices_7d, len(new_devices_7d))
                max_simultaneous_devices_1h = max(max_simultaneous_devices_1h, len(devices_1h))
                if seen_accounts_ever:
                    max_account_add_rate_30d = max(
                        max_account_add_rate_30d,
                        len(new_accounts_30d) / len(seen_accounts_ever),
                    )

                if prev_device_id and device_id != prev_device_id:
                    seconds_since_prev_device_change = (current_time - previous_time) / 1000
                    min_seconds_since_prev_device_change = (
                        seconds_since_prev_device_change
                        if min_seconds_since_prev_device_change is None
                        else min(min_seconds_since_prev_device_change, seconds_since_prev_device_change)
                    )

                if prev_account_id and account_id and account_id != prev_account_id:
                    seconds_since_prev_account_change = (current_time - previous_time) / 1000
                    min_seconds_since_prev_account_change = (
                        seconds_since_prev_account_change
                        if min_seconds_since_prev_account_change is None
                        else min(min_seconds_since_prev_account_change, seconds_since_prev_account_change)
                    )

                if prev_zip_code and zip_code != prev_zip_code:
                    seconds_since_prev_zip_change = (current_time - previous_time) / 1000
                    min_seconds_since_prev_zip_change = (
                        seconds_since_prev_zip_change
                        if min_seconds_since_prev_zip_change is None
                        else min(min_seconds_since_prev_zip_change, seconds_since_prev_zip_change)
                    )

                prev_device_id = device_id
                prev_account_id = account_id
                prev_zip_code = zip_code
                previous_time = current_time

            writer.writerow(
                {
                    "brand": next((brand for brand in brands if brand), ""),
                    "cardTokenUc4": card_token,
                    "firstSeenUtc": times[0],
                    "lastSeenUtc": times[-1],
                    "observedDays": len({value // one_day for value in times}),
                    "txnCount": len(times),
                    "txnCount24hPeak": max_txn_count_24h,
                    "txnCount7dPeak": max_txn_count_7d,
                    "devicesPerCard24h": max_devices_24h,
                    "devicesPerCard7d": max_devices_7d,
                    "devicesPerCard30d": max_devices_30d,
                    "accountsPerCard24h": max_accounts_24h,
                    "accountsPerCard7d": max_accounts_7d,
                    "accountsPerCard30d": max_accounts_30d,
                    "zipsPerCard24h": max_zips_24h,
                    "zipsPerCard7d": max_zips_7d,
                    "fundingSourcesPerCard30d": max_funding_sources_30d,
                    "declinedTxns24hPeak": max_declined_txns_24h,
                    "declineRate24hPeak": round(max_decline_rate_24h, 6),
                    "newDevices7dPeak": max_new_devices_7d,
                    "newAccounts30d": len(seen_accounts_ever),
                    "simultaneousDevices1h": max_simultaneous_devices_1h,
                    "secondsSincePrevDeviceChangeMin": round(min_seconds_since_prev_device_change or 0.0, 3),
                    "secondsSincePrevAccountChangeMin": round(min_seconds_since_prev_account_change or 0.0, 3),
                    "secondsSincePrevZipChangeMin": round(min_seconds_since_prev_zip_change or 0.0, 3),
                    "accountAddRate30d": round(max_account_add_rate_30d, 6),
                    "amountMean": round(sum(amounts) / len(amounts), 6),
                    "amountMax": round(max(amounts), 6),
                    "card_on_flagged_device": card_on_flagged_device,
                }
            )

    return output_path


def prepare_uc4_event_feature_dataframe(csv_path: str | Path) -> pd.DataFrame:
    """Return the cleaned UC4 event-level base dataframe with Pattern-compatible tokens."""
    source = Path(csv_path)
    df = pd.read_csv(
        source,
        usecols=[
            "brand",
            "account_id",
            "device_id",
            "server_timestamp",
            "pan_first_six",
            "pan_last_four",
            "zip_code",
            "funding_source",
            "total_value",
            "merchant_reference",
            "purchase_id",
            "error_code",
        ],
        dtype="string",
    )
    df = df.dropna(
        subset=[
            "device_id",
            "server_timestamp",
            "pan_first_six",
            "pan_last_four",
            "zip_code",
            "purchase_id",
        ]
    ).copy()
    df["device_id"] = _clean_string(df["device_id"])
    df["zip_code"] = _clean_string(df["zip_code"])
    df["purchase_id"] = _clean_string(df["purchase_id"])
    df = df.loc[
        (df["device_id"] != "")
        & (df["zip_code"] != "")
        & (df["purchase_id"] != "")
    ].copy()
    df["utcTime"] = pd.to_datetime(df["server_timestamp"], utc=True, errors="coerce").map(
        lambda value: pd.NA if pd.isna(value) else value.value // 1_000_000
    )
    df = df.dropna(subset=["utcTime"]).copy()
    df["utcTime"] = df["utcTime"].astype("int64")
    df["pan_first_six"] = _clean_string(df["pan_first_six"]).str.zfill(6)
    df["pan_last_four"] = _clean_string(df["pan_last_four"]).str.zfill(4)
    df["brand"] = _clean_string(df["brand"])
    df["account_id"] = _clean_string(df["account_id"])
    df["funding_source"] = _clean_string(df["funding_source"])
    df["merchant_reference"] = _clean_string(df["merchant_reference"])
    df["error_code"] = _clean_string(df["error_code"])
    df["total_value_num"] = pd.to_numeric(df["total_value"], errors="coerce").fillna(0.0)
    df["card_token_uc4"] = df["pan_first_six"] + ":" + df["pan_last_four"] + ":" + df["zip_code"].str.zfill(5)
    df["physical_card_token"] = df["pan_first_six"] + ":" + df["pan_last_four"]
    return df


def _build_uc1_purchase_flag_lookup(
    uc1_event_feature_matrix_csv_path: str | Path | None,
) -> str | None:
    """Build a temporary SQLite lookup of purchaseId -> UC1 Pattern flag."""
    if uc1_event_feature_matrix_csv_path is None:
        return None

    source = Path(uc1_event_feature_matrix_csv_path)
    if not source.exists():
        return None

    handle = tempfile.NamedTemporaryFile(prefix="uc1_purchase_flags_", suffix=".sqlite", delete=False)
    handle.close()
    sqlite_path = handle.name

    connection = sqlite3.connect(sqlite_path)
    try:
        connection.execute(
            """
            CREATE TABLE uc1_flags (
                purchase_id TEXT PRIMARY KEY,
                uc1_flag INTEGER NOT NULL
            )
            """
        )
        for chunk in pd.read_csv(
            source,
            usecols=[
                "purchaseId",
                "pattern_cards_per_device_low",
                "pattern_cards_per_device_high",
            ],
            dtype={
                "purchaseId": "string",
                "pattern_cards_per_device_low": "int64",
                "pattern_cards_per_device_high": "int64",
            },
            chunksize=200_000,
        ):
            rows = [
                (
                    purchase_id,
                    int(bool(low_flag or high_flag)),
                )
                for purchase_id, low_flag, high_flag in zip(
                    chunk["purchaseId"].fillna("").astype("string"),
                    chunk["pattern_cards_per_device_low"],
                    chunk["pattern_cards_per_device_high"],
                    strict=False,
                )
                if purchase_id
            ]
            connection.executemany(
                "INSERT OR REPLACE INTO uc1_flags (purchase_id, uc1_flag) VALUES (?, ?)",
                rows,
            )
        connection.commit()
    finally:
        connection.close()

    return sqlite_path


def _build_uc4_physical_context_lookup(input_csv_path: str | Path) -> str:
    """Build a temporary SQLite lookup of purchaseId -> physical-card context features."""
    base_df = prepare_uc4_event_feature_dataframe(input_csv_path)
    base_df = base_df.sort_values(["physical_card_token", "utcTime"], kind="mergesort")

    handle = tempfile.NamedTemporaryFile(prefix="uc4_physical_ctx_", suffix=".sqlite", delete=False)
    handle.close()
    sqlite_path = handle.name

    connection = sqlite3.connect(sqlite_path)
    try:
        connection.execute(
            """
            CREATE TABLE physical_ctx (
                purchase_id TEXT PRIMARY KEY,
                physical_card_devices_24h INTEGER NOT NULL,
                physical_card_devices_30d INTEGER NOT NULL,
                physical_card_zips_24h INTEGER NOT NULL,
                physical_card_zips_30d INTEGER NOT NULL,
                same_physical_card_multi_zip_24h INTEGER NOT NULL
            )
            """
        )

        one_day = 86_400_000
        thirty_days = 30 * one_day
        rows_to_insert: list[tuple[str, int, int, int, int, int]] = []

        for _, group in base_df.groupby("physical_card_token", sort=False):
            purchase_ids = group["purchase_id"].tolist()
            times = group["utcTime"].tolist()
            device_ids = group["device_id"].tolist()
            zip_codes = group["zip_code"].str.zfill(5).tolist()

            win_24h: deque[tuple[int, str, str]] = deque()
            win_30d: deque[tuple[int, str, str]] = deque()
            devices_24h: Counter[str] = Counter()
            devices_30d: Counter[str] = Counter()
            zips_24h: Counter[str] = Counter()
            zips_30d: Counter[str] = Counter()

            for purchase_id, current_time, device_id, zip_code in zip(
                purchase_ids,
                times,
                device_ids,
                zip_codes,
                strict=False,
            ):
                while win_24h and current_time - win_24h[0][0] > one_day:
                    _, old_device, old_zip = win_24h.popleft()
                    _shrink_counter(devices_24h, old_device)
                    _shrink_counter(zips_24h, old_zip)

                while win_30d and current_time - win_30d[0][0] > thirty_days:
                    _, old_device, old_zip = win_30d.popleft()
                    _shrink_counter(devices_30d, old_device)
                    _shrink_counter(zips_30d, old_zip)

                win_24h.append((current_time, device_id, zip_code))
                win_30d.append((current_time, device_id, zip_code))
                devices_24h[device_id] += 1
                devices_30d[device_id] += 1
                zips_24h[zip_code] += 1
                zips_30d[zip_code] += 1

                rows_to_insert.append(
                    (
                        purchase_id,
                        len(devices_24h),
                        len(devices_30d),
                        len(zips_24h),
                        len(zips_30d),
                        int(len(zips_24h) >= 2),
                    )
                )

                if len(rows_to_insert) >= 100_000:
                    connection.executemany(
                        """
                        INSERT OR REPLACE INTO physical_ctx (
                            purchase_id,
                            physical_card_devices_24h,
                            physical_card_devices_30d,
                            physical_card_zips_24h,
                            physical_card_zips_30d,
                            same_physical_card_multi_zip_24h
                        ) VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        rows_to_insert,
                    )
                    rows_to_insert.clear()

        if rows_to_insert:
            connection.executemany(
                """
                INSERT OR REPLACE INTO physical_ctx (
                    purchase_id,
                    physical_card_devices_24h,
                    physical_card_devices_30d,
                    physical_card_zips_24h,
                    physical_card_zips_30d,
                    same_physical_card_multi_zip_24h
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                rows_to_insert,
            )
        connection.commit()
    finally:
        connection.close()

    return sqlite_path


def write_uc4_event_feature_matrix_csv(
    input_csv_path: str | Path,
    output_csv_path: str | Path,
    uc1_event_feature_matrix_csv_path: str | Path | None = None,
) -> Path:
    """Write the causal event-level UC4 feature matrix described in the POC plan."""
    source_df = prepare_uc4_event_feature_dataframe(input_csv_path)
    source_df = source_df.sort_values(["card_token_uc4", "utcTime"], kind="mergesort")

    output_path = Path(output_csv_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    uc1_lookup_path = _build_uc1_purchase_flag_lookup(uc1_event_feature_matrix_csv_path)
    physical_lookup_path = _build_uc4_physical_context_lookup(input_csv_path)

    uc1_connection = sqlite3.connect(uc1_lookup_path) if uc1_lookup_path else None
    physical_connection = sqlite3.connect(physical_lookup_path)

    try:
        one_hour = 3_600_000
        one_day = 86_400_000
        seven_days = 7 * one_day
        thirty_days = 30 * one_day

        with output_path.open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=UC4_EVENT_FEATURE_COLUMNS)
            writer.writeheader()

            for card_token_uc4, group in source_df.groupby("card_token_uc4", sort=False):
                purchase_ids = group["purchase_id"].tolist()
                times = group["utcTime"].tolist()
                brands = group["brand"].tolist()
                account_ids = group["account_id"].tolist()
                device_ids = group["device_id"].tolist()
                funding_sources = group["funding_source"].tolist()
                merchant_references = group["merchant_reference"].tolist()
                total_values = group["total_value_num"].tolist()
                zip_codes = group["zip_code"].str.zfill(5).tolist()
                physical_card_tokens = group["physical_card_token"].tolist()
                decline_flags = (group["error_code"] != "").astype(int).tolist()

                physical_lookup: dict[str, tuple[int, int, int, int, int]] = {}
                placeholders = ",".join("?" for _ in purchase_ids)
                physical_cursor = physical_connection.execute(
                    f"""
                    SELECT
                        purchase_id,
                        physical_card_devices_24h,
                        physical_card_devices_30d,
                        physical_card_zips_24h,
                        physical_card_zips_30d,
                        same_physical_card_multi_zip_24h
                    FROM physical_ctx
                    WHERE purchase_id IN ({placeholders})
                    """,
                    purchase_ids,
                )
                for row in physical_cursor.fetchall():
                    physical_lookup[row[0]] = (row[1], row[2], row[3], row[4], row[5])

                uc1_flag_lookup: dict[str, int] = {}
                if uc1_connection is not None:
                    uc1_cursor = uc1_connection.execute(
                        f"""
                        SELECT purchase_id, uc1_flag
                        FROM uc1_flags
                        WHERE purchase_id IN ({placeholders})
                        """,
                        purchase_ids,
                    )
                    for row in uc1_cursor.fetchall():
                        uc1_flag_lookup[row[0]] = row[1]

                win_24h: deque[tuple[int, str, str, str, int, int]] = deque()
                win_7d: deque[tuple[int, str, str, str]] = deque()
                win_30d: deque[tuple[int, str, str, str, int, int]] = deque()
                devices_24h: Counter[str] = Counter()
                devices_7d: Counter[str] = Counter()
                devices_30d: Counter[str] = Counter()
                accounts_7d: Counter[str] = Counter()
                accounts_30d: Counter[str] = Counter()
                merchants_24h: Counter[str] = Counter()
                merchants_7d: Counter[str] = Counter()
                funding_sources_30d: Counter[str] = Counter()
                flagged_devices_30d: Counter[str] = Counter()
                hour_bucket_device_counts: dict[int, Counter[str]] = {}
                seen_devices_ever: set[str] = set()
                devices_added_last_7d: deque[tuple[int, str]] = deque()
                new_devices_7d: Counter[str] = Counter()
                failed_txns_24h = 0
                first_seen_time = times[0]
                prev_time: int | None = None
                last_new_device_time: int | None = None

                for purchase_id, current_time, brand, account_id, device_id, funding_source, merchant_reference, total_value, zip_code, physical_card_token, is_decline in zip(
                    purchase_ids,
                    times,
                    brands,
                    account_ids,
                    device_ids,
                    funding_sources,
                    merchant_references,
                    total_values,
                    zip_codes,
                    physical_card_tokens,
                    decline_flags,
                    strict=False,
                ):
                    while win_24h and current_time - win_24h[0][0] > one_day:
                        _, old_device, old_account, old_merchant, old_decline, old_hour_bucket = win_24h.popleft()
                        _shrink_counter(devices_24h, old_device)
                        if old_merchant:
                            _shrink_counter(merchants_24h, old_merchant)
                        failed_txns_24h -= int(old_decline)
                        bucket_counter = hour_bucket_device_counts.get(old_hour_bucket)
                        if bucket_counter is not None:
                            _shrink_counter(bucket_counter, old_device)
                            if not bucket_counter:
                                del hour_bucket_device_counts[old_hour_bucket]

                    while win_7d and current_time - win_7d[0][0] > seven_days:
                        _, old_device, old_account, old_merchant = win_7d.popleft()
                        _shrink_counter(devices_7d, old_device)
                        if old_account:
                            _shrink_counter(accounts_7d, old_account)
                        if old_merchant:
                            _shrink_counter(merchants_7d, old_merchant)

                    while win_30d and current_time - win_30d[0][0] > thirty_days:
                        _, old_device, old_account, old_funding_source, old_uc1_flag, _ = win_30d.popleft()
                        _shrink_counter(devices_30d, old_device)
                        if old_account:
                            _shrink_counter(accounts_30d, old_account)
                        if old_funding_source:
                            _shrink_counter(funding_sources_30d, old_funding_source)
                        if old_uc1_flag:
                            _shrink_counter(flagged_devices_30d, old_device)

                    while devices_added_last_7d and current_time - devices_added_last_7d[0][0] > seven_days:
                        _, old_device = devices_added_last_7d.popleft()
                        _shrink_counter(new_devices_7d, old_device)

                    current_hour_bucket = current_time // one_hour
                    current_uc1_flag = int(uc1_flag_lookup.get(purchase_id, 0))

                    win_24h.append(
                        (
                            current_time,
                            device_id,
                            account_id,
                            merchant_reference,
                            is_decline,
                            current_hour_bucket,
                        )
                    )
                    win_7d.append((current_time, device_id, account_id, merchant_reference))
                    win_30d.append(
                        (
                            current_time,
                            device_id,
                            account_id,
                            funding_source,
                            current_uc1_flag,
                            current_hour_bucket,
                        )
                    )

                    devices_24h[device_id] += 1
                    devices_7d[device_id] += 1
                    devices_30d[device_id] += 1
                    if account_id:
                        accounts_7d[account_id] += 1
                        accounts_30d[account_id] += 1
                    if merchant_reference:
                        merchants_24h[merchant_reference] += 1
                        merchants_7d[merchant_reference] += 1
                    if funding_source:
                        funding_sources_30d[funding_source] += 1
                    if current_uc1_flag:
                        flagged_devices_30d[device_id] += 1

                    failed_txns_24h += int(is_decline)
                    hour_bucket_counter = hour_bucket_device_counts.setdefault(current_hour_bucket, Counter())
                    hour_bucket_counter[device_id] += 1

                    seconds_since_prev_card_event = 0.0 if prev_time is None else (current_time - prev_time) / 1000
                    if device_id not in seen_devices_ever:
                        seen_devices_ever.add(device_id)
                        devices_added_last_7d.append((current_time, device_id))
                        new_devices_7d[device_id] += 1
                        seconds_since_prev_new_device = (
                            0.0 if last_new_device_time is None else (current_time - last_new_device_time) / 1000
                        )
                        last_new_device_time = current_time
                    else:
                        seconds_since_prev_new_device = 0.0

                    physical_ctx = physical_lookup.get(purchase_id, (1, 1, 1, 1, 0))

                    writer.writerow(
                        {
                            "eventType": "retail_ticket_purchase",
                            "brand": brand,
                            "accountId": account_id,
                            "purchaseId": purchase_id,
                            "deviceId": device_id,
                            "utcTime": current_time,
                            "fundingSource": funding_source,
                            "merchantReference": merchant_reference,
                            "totalValue": round(float(total_value), 6),
                            "zipCode": zip_code,
                            "cardTokenUc4": card_token_uc4,
                            "physicalCardToken": physical_card_token,
                            "isDeclineEvent": int(is_decline),
                            "devices_per_card_24h": len(devices_24h),
                            "devices_per_card_7d": len(devices_7d),
                            "devices_per_card_30d": len(devices_30d),
                            "accounts_per_card_7d": len(accounts_7d),
                            "accounts_per_card_30d": len(accounts_30d),
                            "simultaneous_devices": len(hour_bucket_counter),
                            "device_add_rate": round(len(new_devices_7d) / max(len(seen_devices_ever), 1), 6),
                            "card_on_flagged_device": int(bool(flagged_devices_30d)),
                            "txns_per_card_24h": len(win_24h),
                            "txns_per_card_7d": len(win_7d),
                            "unique_merchants_card_24h": len(merchants_24h),
                            "unique_merchants_card_7d": len(merchants_7d),
                            "funding_sources_per_card_30d": len(funding_sources_30d),
                            "failed_txns_card_24h": failed_txns_24h,
                            "decline_rate_card_24h": round(failed_txns_24h / len(win_24h), 6),
                            "seconds_since_prev_card_event": round(seconds_since_prev_card_event, 3),
                            "seconds_since_prev_new_device": round(seconds_since_prev_new_device, 3),
                            "days_since_first_card_seen": round((current_time - first_seen_time) / one_day, 6),
                            "max_devices_any_hour_24h": max(len(counter) for counter in hour_bucket_device_counts.values()),
                            "physical_card_devices_24h": physical_ctx[0],
                            "physical_card_devices_30d": physical_ctx[1],
                            "physical_card_zips_24h": physical_ctx[2],
                            "physical_card_zips_30d": physical_ctx[3],
                            "same_physical_card_multi_zip_24h": physical_ctx[4],
                        }
                    )

                    prev_time = current_time

    finally:
        if uc1_connection is not None:
            uc1_connection.close()
        physical_connection.close()
        if uc1_lookup_path and os.path.exists(uc1_lookup_path):
            os.remove(uc1_lookup_path)
        if physical_lookup_path and os.path.exists(physical_lookup_path):
            os.remove(physical_lookup_path)

    return output_path


def _extract_lat_lon(series: pd.Series, key: str) -> pd.Series:
    pattern = rf"{key}=(-?\d+(?:\.\d+)?)"
    return pd.to_numeric(series.str.extract(pattern, expand=False), errors="coerce")


def prepare_uc2_feature_dataframe(
    activations_csv_path: str | Path,
    scans_csv_path: str | Path,
    tickets_csv_path: str | Path,
) -> pd.DataFrame:
    """Return a UC2 event dataframe with activation and handheld scan features."""
    activations = pd.read_csv(
        activations_csv_path,
        usecols=[
            "brand",
            "account_id",
            "ticket_id",
            "server_timestamp",
            "device_timestamp",
        ],
        dtype="string",
    )
    activation_server_ts = pd.to_datetime(activations["server_timestamp"], utc=True, errors="coerce")
    activation_device_ts = pd.to_datetime(activations["device_timestamp"], utc=True, errors="coerce")
    activation_df = pd.DataFrame(
        {
            "eventType": "activation",
            "brand": activations["brand"].str.strip(),
            "accountId": activations["account_id"].str.strip(),
            "ticketId": activations["ticket_id"].str.strip(),
            "utcTime": activation_server_ts.map(
                lambda value: pd.NA if pd.isna(value) else value.value // 1_000_000
            ),
            "activationTimestamp": activation_device_ts.map(
                lambda value: pd.NA if pd.isna(value) else value.value // 1_000_000
            ),
            "activationTimestampUTC": activation_server_ts.map(
                lambda value: pd.NA if pd.isna(value) else value.value // 1_000_000
            ),
            "deviceType": pd.NA,
            "scannedAt": pd.NA,
            "scanTime": pd.NA,
            "vehicleId": pd.NA,
            "latitude": pd.NA,
            "longitude": pd.NA,
        }
    )

    ticket_accounts = pd.read_csv(
        tickets_csv_path,
        usecols=["ticket_id", "account_id"],
        dtype="string",
    ).dropna(subset=["ticket_id"]).drop_duplicates(subset=["ticket_id"])

    scans = pd.read_csv(
        scans_csv_path,
        usecols=[
            "brand",
            "ticket_id",
            "server_timestamp",
            "device_timestamp",
            "device_type",
            "scanned_at",
            "vehicle_id",
            "location",
        ],
        dtype="string",
    )
    scans = scans.loc[scans["device_type"] == "3"].copy()
    scans = scans.merge(ticket_accounts, on="ticket_id", how="left")
    scan_server_ts = pd.to_datetime(scans["server_timestamp"], utc=True, errors="coerce")
    scan_device_ts = pd.to_datetime(scans["device_timestamp"], utc=True, errors="coerce")
    location = scans["location"].fillna("").astype("string")
    scan_df = pd.DataFrame(
        {
            "eventType": "scan",
            "brand": scans["brand"].str.strip(),
            "accountId": scans["account_id"].str.strip(),
            "ticketId": scans["ticket_id"].str.strip(),
            "utcTime": scan_server_ts.map(
                lambda value: pd.NA if pd.isna(value) else value.value // 1_000_000
            ),
            "activationTimestamp": pd.NA,
            "activationTimestampUTC": pd.NA,
            "deviceType": pd.to_numeric(scans["device_type"], errors="coerce"),
            "scannedAt": scans["scanned_at"].fillna("").astype("string").str.strip(),
            "scanTime": scan_device_ts.map(
                lambda value: pd.NA if pd.isna(value) else value.value // 1_000_000
            ),
            "vehicleId": scans["vehicle_id"].str.strip(),
            "latitude": _extract_lat_lon(location, "lat"),
            "longitude": _extract_lat_lon(location, "lon"),
        }
    )
    scan_df.loc[scan_df["scannedAt"] == "", "scannedAt"] = location.loc[scan_df["scannedAt"] == ""]

    combined = pd.concat([activation_df, scan_df], ignore_index=True)
    combined = combined.dropna(subset=["ticketId", "utcTime"])
    return combined[UC2_REQUIRED_COLUMNS]


def write_uc2_feature_csv(
    activations_csv_path: str | Path,
    scans_csv_path: str | Path,
    tickets_csv_path: str | Path,
    output_csv_path: str | Path,
) -> Path:
    output_path = Path(output_csv_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    prepare_uc2_feature_dataframe(
        activations_csv_path,
        scans_csv_path,
        tickets_csv_path,
    ).to_csv(output_path, index=False)
    return output_path


def prepare_uc4_feature_dataframe(csv_path: str | Path) -> pd.DataFrame:
    """Return a UC4 dataframe with the required token fields and supporting features."""
    source = Path(csv_path)
    df = pd.read_csv(
        source,
        usecols=[
            "brand",
            "account_id",
            "device_id",
            "server_timestamp",
            "pan_first_six",
            "pan_last_four",
            "zip_code",
            "funding_source",
            "total_value",
            "merchant_reference",
        ],
        dtype={
            "brand": "string",
            "account_id": "string",
            "device_id": "string",
            "server_timestamp": "string",
            "pan_first_six": "string",
            "pan_last_four": "string",
            "zip_code": "string",
            "funding_source": "string",
            "merchant_reference": "string",
        },
    )
    parsed_timestamp = pd.to_datetime(df["server_timestamp"], utc=True, errors="coerce")
    pan_first = df["pan_first_six"].str.strip().str.zfill(6)
    pan_last = df["pan_last_four"].str.strip().str.zfill(4)
    zip_code = df["zip_code"].str.strip()
    cleaned = pd.DataFrame(
        {
            "brand": df["brand"].str.strip(),
            "accountId": df["account_id"].str.strip(),
            "deviceId": df["device_id"].str.strip(),
            "utcTime": parsed_timestamp.map(
                lambda value: pd.NA if pd.isna(value) else value.value // 1_000_000
            ),
            "panFirstSix": pan_first,
            "panLastFour": pan_last,
            "zipCode": zip_code,
            "fundingSource": df["funding_source"].str.strip(),
            "totalValue": pd.to_numeric(df["total_value"], errors="coerce"),
            "merchantReference": df["merchant_reference"].str.strip(),
            "cardTokenUc4": pan_first + ":" + pan_last,
        }
    )
    cleaned = cleaned.dropna(
        subset=["deviceId", "utcTime", "panFirstSix", "panLastFour", "zipCode"]
    )
    cleaned = cleaned.loc[(cleaned["deviceId"] != "") & (cleaned["zipCode"] != "")]
    return cleaned[UC4_REQUIRED_COLUMNS]


def write_uc4_feature_csv(input_csv_path: str | Path, output_csv_path: str | Path) -> Path:
    output_path = Path(output_csv_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    prepare_uc4_feature_dataframe(input_csv_path).to_csv(output_path, index=False)
    return output_path


def init_sml(server: str, key_id: str, secret_key: str) -> None:
    """Initialize the local pymetry client."""
    pymetry.init_conf(
        {
            "SERVER": server,
            "SYM_KEY_ID": key_id,
            "SYM_SECRET_KEY": secret_key,
        }
    )


def create_or_reuse_project(
    project_id: str,
    *,
    project_type: str = "gpu",
    enable_histogram: bool | None = None,
) -> dict:
    """Create a project if it does not already exist."""
    projects = pym_project.list_projects()
    existing = set(projects.value.get("stringList", {}).get("values", []))
    if any(item.split(":")[0] == project_id for item in existing):
        result = {"action": "reused", "project_id": project_id}
        if enable_histogram is not None:
            result["histogram"] = set_project_histogram_enabled(
                project_id,
                enable_histogram,
            )
        return result

    response = pym_project.create_project(project_id, project_type=project_type)
    result = {
        "action": "created",
        "project_id": project_id,
        "status_code": response.statuscode,
        "response": response.json,
    }
    if enable_histogram is not None:
        result["histogram"] = set_project_histogram_enabled(project_id, enable_histogram)
    return result


def replace_project(
    project_id: str,
    *,
    project_type: str = "gpu",
    enable_histogram: bool | None = None,
) -> dict:
    """Delete an existing project, if present, and recreate it."""
    projects = pym_project.list_projects()
    existing = set(projects.value.get("stringList", {}).get("values", []))
    result: dict[str, object] = {"project_id": project_id}

    if any(item.split(":")[0] == project_id for item in existing):
        delete_response = pym_project.delete_project(project_id)
        result["deleted"] = {
            "status_code": delete_response.statuscode,
            "response": delete_response.json,
        }
    else:
        result["deleted"] = None

    result["project"] = create_or_reuse_project(
        project_id,
        project_type=project_type,
        enable_histogram=enable_histogram,
    )
    return result


def set_project_histogram_enabled(project_id: str, enabled: bool = True) -> dict:
    """Enable or disable histograms for a SymetryML project."""
    enabled_query = "true" if enabled else "false"
    requesturl = (
        pymetry.conf["server"]
        + "/symetry/rest/"
        + pymetry.conf["sym_key_id"]
        + "/projects/"
        + project_id
        + "/histogramEnable?enable="
        + enabled_query
    )
    response = execute_rest_call("POST", requesturl)
    return {
        "project_id": project_id,
        "enabled": enabled,
        "status_code": response.statuscode,
        "response": response.json,
    }


def upload_dataframe_to_project(project_id: str, dataframe: pd.DataFrame) -> dict:
    """Stream a dataframe into an existing SymetryML project."""
    sml_json = pandas_df_to_sml_json(dataframe, ["S", "C", "S", "S"])
    response = pym_learn.stream_data_to_project(project_id, sml_json)
    return {
        "project_id": project_id,
        "rows_sent": len(dataframe),
        "status_code": response.statuscode,
        "response": response.json,
    }


def upload_dataframe_with_types_to_project(
    project_id: str,
    dataframe: pd.DataFrame,
    attr_types: list[str],
) -> dict:
    """Stream a typed dataframe into an existing SymetryML project."""
    sml_json = pandas_df_to_sml_json(dataframe, attr_types)
    response = pym_learn.stream_data_to_project(project_id, sml_json)
    return {
        "project_id": project_id,
        "rows_sent": len(dataframe),
        "status_code": response.statuscode,
        "response": response.json,
    }


def upload_csv_to_project_in_chunks(
    project_id: str,
    csv_path: str | Path,
    *,
    chunk_size: int = 1000,
    start_row: int = 0,
) -> dict:
    """Stream a cleaned UC1 CSV into SymetryML in manageable chunks."""
    total_rows = 0
    chunks_sent = 0
    last_response: dict = {}

    for chunk in pd.read_csv(
        csv_path,
        dtype={
            "deviceId": "string",
            "utcTime": "int64",
            "panFirstSix": "string",
            "panLastFour": "string",
        },
        chunksize=chunk_size,
        skiprows=range(1, start_row + 1) if start_row else None,
    ):
        upload = upload_dataframe_to_project(project_id, chunk)
        total_rows += len(chunk)
        chunks_sent += 1
        last_response = upload

    return {
        "project_id": project_id,
        "start_row": start_row,
        "rows_sent": total_rows,
        "chunks_sent": chunks_sent,
        "last_status_code": last_response.get("status_code"),
        "last_response": last_response.get("response"),
    }


def upload_typed_csv_to_project_in_chunks(
    project_id: str,
    csv_path: str | Path,
    *,
    dtype_map: dict[str, str],
    attr_types: list[str],
    chunk_size: int = 1000,
    start_row: int = 0,
) -> dict:
    """Stream a typed CSV into SymetryML in manageable chunks."""
    total_rows = 0
    chunks_sent = 0
    last_response: dict = {}

    for chunk in pd.read_csv(
        csv_path,
        dtype=dtype_map,
        chunksize=chunk_size,
        skiprows=range(1, start_row + 1) if start_row else None,
    ):
        upload = upload_dataframe_with_types_to_project(project_id, chunk, attr_types)
        total_rows += len(chunk)
        chunks_sent += 1
        last_response = upload

    return {
        "project_id": project_id,
        "start_row": start_row,
        "rows_sent": total_rows,
        "chunks_sent": chunks_sent,
        "last_status_code": last_response.get("status_code"),
        "last_response": last_response.get("response"),
    }


def upload_uc1_feature_matrix_csv_in_chunks(
    project_id: str,
    csv_path: str | Path,
    *,
    chunk_size: int = 1000,
    start_row: int = 0,
) -> dict:
    """Stream the UC1 engineered feature matrix with explicit SML types."""
    return upload_typed_csv_to_project_in_chunks(
        project_id,
        csv_path,
        dtype_map=UC1_ENGINEERED_FEATURE_DTYPE_MAP,
        attr_types=UC1_ENGINEERED_FEATURE_ATTR_TYPES,
        chunk_size=chunk_size,
        start_row=start_row,
    )


def upload_uc1_event_feature_matrix_csv_in_chunks(
    project_id: str,
    csv_path: str | Path,
    *,
    chunk_size: int = 1000,
    start_row: int = 0,
) -> dict:
    """Stream the UC1 causal event feature matrix with explicit SML types."""
    return upload_typed_csv_to_project_in_chunks(
        project_id,
        csv_path,
        dtype_map=UC1_EVENT_FEATURE_DTYPE_MAP,
        attr_types=UC1_EVENT_FEATURE_ATTR_TYPES,
        chunk_size=chunk_size,
        start_row=start_row,
    )


def upload_uc3_feature_matrix_csv_in_chunks(
    project_id: str,
    csv_path: str | Path,
    *,
    chunk_size: int = 1000,
    start_row: int = 0,
) -> dict:
    """Stream the UC3 causal event feature matrix with explicit SML types."""
    return upload_typed_csv_to_project_in_chunks(
        project_id,
        csv_path,
        dtype_map=UC3_EVENT_FEATURE_DTYPE_MAP,
        attr_types=UC3_EVENT_FEATURE_ATTR_TYPES,
        chunk_size=chunk_size,
        start_row=start_row,
    )


def upload_uc4_feature_matrix_csv_in_chunks(
    project_id: str,
    csv_path: str | Path,
    *,
    chunk_size: int = 1000,
    start_row: int = 0,
) -> dict:
    """Stream the UC4 card-level feature matrix with explicit SML types."""
    return upload_typed_csv_to_project_in_chunks(
        project_id,
        csv_path,
        dtype_map=UC4_ENGINEERED_FEATURE_DTYPE_MAP,
        attr_types=UC4_ENGINEERED_FEATURE_ATTR_TYPES,
        chunk_size=chunk_size,
        start_row=start_row,
    )


def upload_uc4_event_feature_matrix_csv_in_chunks(
    project_id: str,
    csv_path: str | Path,
    *,
    chunk_size: int = 1000,
    start_row: int = 0,
) -> dict:
    """Stream the UC4 event-level feature matrix with explicit SML types."""
    return upload_typed_csv_to_project_in_chunks(
        project_id,
        csv_path,
        dtype_map=UC4_EVENT_FEATURE_DTYPE_MAP,
        attr_types=UC4_EVENT_FEATURE_ATTR_TYPES,
        chunk_size=chunk_size,
        start_row=start_row,
    )


def upload_uc1_index_csv(
    input_csv_path: str | Path,
    *,
    project_id: str,
    server: str,
    key_id: str,
    secret_key: str,
    output_csv_path: str | Path | None = None,
    chunk_size: int = 1000,
    start_row: int = 0,
) -> dict:
    """Prepare the UC1-only file and upload it to SymetryML."""
    cleaned = prepare_uc1_index_dataframe(input_csv_path)
    upload_source: Path | None = None
    if output_csv_path is not None:
        output_path = Path(output_csv_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        cleaned.to_csv(output_path, index=False)
        upload_source = output_path

    init_sml(server, key_id, secret_key)
    project_result = create_or_reuse_project(project_id)
    if upload_source is not None:
        upload_result = upload_csv_to_project_in_chunks(
            project_id,
            upload_source,
            chunk_size=chunk_size,
            start_row=start_row,
        )
    else:
        upload_result = upload_dataframe_to_project(project_id, cleaned)
    return {
        "project": project_result,
        "upload": upload_result,
    }


def rebuild_uc1_event_project(
    input_csv_path: str | Path,
    *,
    project_id: str,
    server: str,
    key_id: str,
    secret_key: str,
    output_csv_path: str | Path,
    chunk_size: int = 20000,
    start_row: int = 0,
    project_type: str = "gpu",
    enable_histogram: bool | None = None,
) -> dict:
    """Create a fresh causal UC1 event project and upload it in chunks."""
    feature_csv_path = write_uc1_event_feature_matrix_csv(input_csv_path, output_csv_path)
    init_sml(server, key_id, secret_key)
    project_result = replace_project(
        project_id,
        project_type=project_type,
        enable_histogram=enable_histogram,
    )
    upload_result = upload_uc1_event_feature_matrix_csv_in_chunks(
        project_id,
        feature_csv_path,
        chunk_size=chunk_size,
        start_row=start_row,
    )
    return {
        "feature_csv_path": str(feature_csv_path),
        "project": project_result,
        "upload": upload_result,
    }


def rebuild_uc3_event_project(
    input_csv_path: str | Path,
    *,
    project_id: str,
    server: str,
    key_id: str,
    secret_key: str,
    output_csv_path: str | Path,
    chunk_size: int = 20000,
    start_row: int = 0,
    project_type: str = "gpu",
    enable_histogram: bool | None = None,
) -> dict:
    """Create a fresh causal UC3 event project and upload it in chunks."""
    feature_csv_path = write_uc3_feature_matrix_csv(input_csv_path, output_csv_path)
    init_sml(server, key_id, secret_key)
    project_result = replace_project(
        project_id,
        project_type=project_type,
        enable_histogram=enable_histogram,
    )
    upload_result = upload_uc3_feature_matrix_csv_in_chunks(
        project_id,
        feature_csv_path,
        chunk_size=chunk_size,
        start_row=start_row,
    )
    return {
        "feature_csv_path": str(feature_csv_path),
        "project": project_result,
        "upload": upload_result,
    }


def rebuild_uc4_feature_project(
    input_csv_path: str | Path,
    *,
    project_id: str,
    server: str,
    key_id: str,
    secret_key: str,
    output_csv_path: str | Path,
    uc1_feature_matrix_csv_path: str | Path | None = None,
    chunk_size: int = 20000,
    start_row: int = 0,
    project_type: str = "gpu",
    enable_histogram: bool | None = None,
) -> dict:
    """Create a fresh UC4 card-level feature project and upload it in chunks."""
    feature_csv_path = write_uc4_feature_matrix_csv(
        input_csv_path,
        output_csv_path,
        uc1_feature_matrix_csv_path=uc1_feature_matrix_csv_path,
    )
    init_sml(server, key_id, secret_key)
    project_result = replace_project(
        project_id,
        project_type=project_type,
        enable_histogram=enable_histogram,
    )
    upload_result = upload_uc4_feature_matrix_csv_in_chunks(
        project_id,
        feature_csv_path,
        chunk_size=chunk_size,
        start_row=start_row,
    )
    return {
        "feature_csv_path": str(feature_csv_path),
        "project": project_result,
        "upload": upload_result,
    }


def rebuild_uc4_event_project(
    input_csv_path: str | Path,
    *,
    project_id: str,
    server: str,
    key_id: str,
    secret_key: str,
    output_csv_path: str | Path,
    uc1_event_feature_matrix_csv_path: str | Path | None = None,
    chunk_size: int = 20000,
    start_row: int = 0,
    project_type: str = "gpu",
    enable_histogram: bool | None = True,
) -> dict:
    """Create a fresh causal UC4 event project and upload it in chunks."""
    feature_csv_path = write_uc4_event_feature_matrix_csv(
        input_csv_path,
        output_csv_path,
        uc1_event_feature_matrix_csv_path=uc1_event_feature_matrix_csv_path,
    )
    init_sml(server, key_id, secret_key)
    project_result = replace_project(
        project_id,
        project_type=project_type,
        enable_histogram=enable_histogram,
    )
    upload_result = upload_uc4_event_feature_matrix_csv_in_chunks(
        project_id,
        feature_csv_path,
        chunk_size=chunk_size,
        start_row=start_row,
    )
    return {
        "feature_csv_path": str(feature_csv_path),
        "project": project_result,
        "upload": upload_result,
    }
