from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

import fraud_detection_lab.symetry_upload as symetry_upload
from fraud_detection_lab.uc1_modeling import write_uc1_event_submission_report


def test_write_uc1_event_feature_matrix_csv_builds_causal_event_features(
    tmp_path: Path,
) -> None:
    input_path = tmp_path / "uc1_input.csv"
    output_path = tmp_path / "uc1_event_matrix.csv"

    pd.DataFrame(
        [
            {
                "brand": "AGENCY_1",
                "account_id": "acct-1",
                "channel": "Mobile",
                "card_type": "Visa",
                "cards_in_transaction": 1,
                "nb_tickets": 1,
                "nb_products": 1,
                "device_id": "device-1",
                "server_timestamp": "2025-07-01T00:00:00Z",
                "pan_first_six": "111111",
                "pan_last_four": "1111",
                "funding_source": "New",
                "merchant_reference": "m1",
                "purchase_id": "p1",
                "total_value": "10.00",
                "error_code": "",
            },
            {
                "brand": "AGENCY_1",
                "account_id": "acct-1",
                "channel": "Mobile",
                "card_type": "MasterCard",
                "cards_in_transaction": 2,
                "nb_tickets": 2,
                "nb_products": 1,
                "device_id": "device-1",
                "server_timestamp": "2025-07-01T00:30:00Z",
                "pan_first_six": "222222",
                "pan_last_four": "2222",
                "funding_source": "New",
                "merchant_reference": "m2",
                "purchase_id": "p2",
                "total_value": "20.00",
                "error_code": "DECLINED",
            },
            {
                "brand": "AGENCY_1",
                "account_id": "acct-2",
                "channel": "Web",
                "card_type": "Amex",
                "cards_in_transaction": 1,
                "nb_tickets": 1,
                "nb_products": 2,
                "device_id": "device-1",
                "server_timestamp": "2025-07-01T00:50:00Z",
                "pan_first_six": "333333",
                "pan_last_four": "3333",
                "funding_source": "VaultReuse",
                "merchant_reference": "m3",
                "purchase_id": "p3",
                "total_value": "30.00",
                "error_code": "",
            },
            {
                "brand": "AGENCY_1",
                "account_id": "acct-2",
                "channel": "POS",
                "card_type": "Visa",
                "cards_in_transaction": 1,
                "nb_tickets": 3,
                "nb_products": 2,
                "device_id": "device-1",
                "server_timestamp": "2025-07-01T02:00:00Z",
                "pan_first_six": "444444",
                "pan_last_four": "4444",
                "funding_source": "New",
                "merchant_reference": "m4",
                "purchase_id": "p4",
                "total_value": "40.00",
                "error_code": "",
            },
        ]
    ).to_csv(input_path, index=False)

    symetry_upload.write_uc1_event_feature_matrix_csv(input_path, output_path)
    df = pd.read_csv(output_path)

    third = df.iloc[2]
    assert third["cards_per_device_1h"] == 3
    assert third["cards_per_device_24h"] == 3
    assert third["new_cards_entered_24h"] == 2
    assert third["unique_new_cards_1h"] == 2
    assert third["failed_txns_device_1h"] == 1
    assert third["cardsInTransaction"] == 1
    assert third["nbTickets"] == 1
    assert third["nbProducts"] == 2
    assert third["rolling_decline_count"] == 1
    assert third["cumulative_unique_cards"] == 3
    assert third["unique_accounts_30d"] == 2
    assert third["card_type_Amex"] == 1
    assert third["channel_web"] == 1
    assert third["decline_rate_24h"] == pytest.approx(1 / 3)
    assert third["pattern_cards_per_device_low"] == 0
    assert third["pattern_cards_per_device_high"] == 0

    fourth = df.iloc[3]
    assert fourth["cards_per_device_1h"] == 1
    assert fourth["cards_per_device_24h"] == 4
    assert fourth["new_cards_entered_10m"] == 1
    assert fourth["new_cards_entered_24h"] == 3
    assert fourth["unique_new_cards_24h"] == 3
    assert fourth["card_add_rate"] == 0.75
    assert fourth["failed_txns_device_24h"] == 1
    assert fourth["decline_ratio"] == pytest.approx(0.25)
    assert fourth["decline_rate_24h"] == pytest.approx(0.25)
    assert fourth["seconds_since_prev_new_card"] == 5400.0
    assert fourth["inter_arrival_rate"] == pytest.approx(2 / 3, rel=1e-6)
    assert fourth["max_cards_any_hour"] == 3
    assert fourth["cumulative_unique_cards"] == 4
    assert fourth["unique_accounts_30d"] == 2
    assert fourth["card_type_Visa"] == 1
    assert fourth["channel_pos"] == 1
    assert fourth["pattern_cards_per_device_low"] == 0
    assert fourth["pattern_cards_per_device_high"] == 0


def test_replace_project_deletes_existing_project_before_recreating(
    monkeypatch,
) -> None:
    deleted: list[str] = []

    def fake_delete(project_id: str) -> SimpleNamespace:
        deleted.append(project_id)
        return SimpleNamespace(statuscode=200, json={"ok": True})

    def fake_create_or_reuse_project(
        project_id: str,
        *,
        project_type: str = "gpu",
        enable_histogram: bool | None = None,
    ) -> dict:
        return {
            "project_id": project_id,
            "project_type": project_type,
            "enable_histogram": enable_histogram,
        }

    monkeypatch.setattr(
        symetry_upload.pym_project,
        "list_projects",
        lambda: SimpleNamespace(value={"stringList": {"values": ["uc1-live:gpu"]}}),
    )
    monkeypatch.setattr(symetry_upload.pym_project, "delete_project", fake_delete)
    monkeypatch.setattr(
        symetry_upload,
        "create_or_reuse_project",
        fake_create_or_reuse_project,
    )

    result = symetry_upload.replace_project(
        "uc1-live",
        project_type="cpu",
        enable_histogram=True,
    )

    assert deleted == ["uc1-live"]
    assert result["deleted"] == {"status_code": 200, "response": {"ok": True}}
    assert result["project"] == {
        "project_id": "uc1-live",
        "project_type": "cpu",
        "enable_histogram": True,
    }


def test_replace_project_skips_delete_when_project_is_absent(monkeypatch) -> None:
    monkeypatch.setattr(
        symetry_upload.pym_project,
        "list_projects",
        lambda: SimpleNamespace(value={"stringList": {"values": ["another-project:gpu"]}}),
    )
    monkeypatch.setattr(
        symetry_upload,
        "create_or_reuse_project",
        lambda project_id, **_: {"project_id": project_id, "action": "created"},
    )

    result = symetry_upload.replace_project("uc1-fresh")

    assert result["deleted"] is None
    assert result["project"] == {"project_id": "uc1-fresh", "action": "created"}


def test_write_uc1_event_feature_matrix_uses_exact_pattern_new_card_windows(
    tmp_path: Path,
) -> None:
    input_path = tmp_path / "uc1_pattern_input.csv"
    output_path = tmp_path / "uc1_pattern_matrix.csv"

    pd.DataFrame(
        [
            {
                "brand": "AGENCY_1",
                "account_id": "acct-1",
                "channel": "Mobile",
                "card_type": "Visa",
                "cards_in_transaction": 1,
                "nb_tickets": 1,
                "nb_products": 1,
                "device_id": "device-1",
                "server_timestamp": "2025-07-01T00:00:00Z",
                "pan_first_six": "111111",
                "pan_last_four": "1111",
                "funding_source": "New",
                "merchant_reference": "m1",
                "purchase_id": "p1",
                "total_value": "10.00",
                "error_code": "",
            },
            {
                "brand": "AGENCY_1",
                "account_id": "acct-1",
                "channel": "Mobile",
                "card_type": "Visa",
                "cards_in_transaction": 1,
                "nb_tickets": 1,
                "nb_products": 1,
                "device_id": "device-1",
                "server_timestamp": "2025-07-01T00:15:00Z",
                "pan_first_six": "222222",
                "pan_last_four": "2222",
                "funding_source": "New",
                "merchant_reference": "m2",
                "purchase_id": "p2",
                "total_value": "10.00",
                "error_code": "",
            },
            {
                "brand": "AGENCY_1",
                "account_id": "acct-1",
                "channel": "Mobile",
                "card_type": "Visa",
                "cards_in_transaction": 1,
                "nb_tickets": 1,
                "nb_products": 1,
                "device_id": "device-1",
                "server_timestamp": "2025-07-01T00:30:00Z",
                "pan_first_six": "333333",
                "pan_last_four": "3333",
                "funding_source": "New",
                "merchant_reference": "m3",
                "purchase_id": "p3",
                "total_value": "10.00",
                "error_code": "",
            },
            {
                "brand": "AGENCY_1",
                "account_id": "acct-1",
                "channel": "Mobile",
                "card_type": "Visa",
                "cards_in_transaction": 1,
                "nb_tickets": 1,
                "nb_products": 1,
                "device_id": "device-1",
                "server_timestamp": "2025-07-01T12:00:00Z",
                "pan_first_six": "444444",
                "pan_last_four": "4444",
                "funding_source": "New",
                "merchant_reference": "m4",
                "purchase_id": "p4",
                "total_value": "10.00",
                "error_code": "",
            },
        ]
    ).to_csv(input_path, index=False)

    symetry_upload.write_uc1_event_feature_matrix_csv(input_path, output_path)
    df = pd.read_csv(output_path)

    third = df.iloc[2]
    fourth = df.iloc[3]

    assert third["unique_new_cards_1h"] == 3
    assert third["pattern_cards_per_device_low"] == 1
    assert third["pattern_cards_per_device_high"] == 0

    assert fourth["unique_new_cards_24h"] == 4
    assert fourth["pattern_cards_per_device_low"] == 0
    assert fourth["pattern_cards_per_device_high"] == 1


def test_write_uc1_event_submission_report_aggregates_model_overlap(
    tmp_path: Path,
) -> None:
    output_path = tmp_path / "uc1_report.csv"
    top_predictions_df = pd.DataFrame(
        [
            {
                "purchaseId": "p1",
                "deviceId": "d1",
                "utcTime": 1,
                "accountId": "a1",
                "eventType": "retail_ticket_purchase",
                "fundingSource": "New",
                "merchantReference": "m1",
                "totalValue": 10.0,
                "pattern_cards_per_device_low": 1,
                "pattern_cards_per_device_high": 0,
                "cards_per_device_1h": 3,
                "cards_per_device_24h": 4,
                "cards_per_device_7d": 4,
                "cards_per_device_30d": 4,
                "unique_new_cards_10m": 2,
                "unique_new_cards_1h": 2,
                "unique_new_cards_24h": 2,
                "inter_arrival_rate": 1.0,
                "rolling_decline_count": 2,
                "failed_txns_device_24h": 2,
                "decline_rate_24h": 0.5,
                "card_bin_diversity_7d": 3,
                "card_add_rate": 0.5,
                "cumulative_unique_cards": 4,
                "unique_accounts_30d": 1,
                "cardsInTransaction": 1,
                "nbTickets": 1,
                "nbProducts": 1,
                "model_id": "M1",
                "score_column": "oscore",
                "score": 0.9,
                "model_rank": 1,
            },
            {
                "purchaseId": "p1",
                "deviceId": "d1",
                "utcTime": 1,
                "accountId": "a1",
                "eventType": "retail_ticket_purchase",
                "fundingSource": "New",
                "merchantReference": "m1",
                "totalValue": 10.0,
                "pattern_cards_per_device_low": 1,
                "pattern_cards_per_device_high": 0,
                "cards_per_device_1h": 3,
                "cards_per_device_24h": 4,
                "cards_per_device_7d": 4,
                "cards_per_device_30d": 4,
                "unique_new_cards_10m": 2,
                "unique_new_cards_1h": 2,
                "unique_new_cards_24h": 2,
                "inter_arrival_rate": 1.0,
                "rolling_decline_count": 2,
                "failed_txns_device_24h": 2,
                "decline_rate_24h": 0.5,
                "card_bin_diversity_7d": 3,
                "card_add_rate": 0.5,
                "cumulative_unique_cards": 4,
                "unique_accounts_30d": 1,
                "cardsInTransaction": 1,
                "nbTickets": 1,
                "nbProducts": 1,
                "model_id": "M2",
                "score_column": "hbascore",
                "score": 8.0,
                "model_rank": 2,
            },
        ]
    )

    report = write_uc1_event_submission_report(
        top_predictions_df=top_predictions_df,
        output_csv_path=output_path,
        top_n=10,
    )

    assert len(report) == 1
    assert report.iloc[0]["overlap_count"] == 2
    assert report.iloc[0]["best_oscore"] == pytest.approx(0.9)
    assert report.iloc[0]["best_hbascore"] == pytest.approx(8.0)
    assert output_path.exists()


def test_write_uc3_feature_matrix_csv_builds_event_level_zip_velocity_features(
    tmp_path: Path,
) -> None:
    input_path = tmp_path / "uc3_input.csv"
    output_path = tmp_path / "uc3_event_matrix.csv"

    pd.DataFrame(
        [
                {
                    "brand": "AGENCY_2",
                    "account_id": "acct-1",
                    "channel": "Mobile",
                    "card_type": "Visa",
                    "purchase_id": "p1",
                    "device_id": "device-zip-1",
                "server_timestamp": "2025-07-01T00:00:00Z",
                "pan_first_six": "111111",
                "pan_last_four": "1111",
                "zip_code": "10001",
                "error_code": "DECLINED",
                "funding_source": "New",
                "merchant_reference": "m1",
                "total_value": "10.00",
            },
                {
                    "brand": "AGENCY_2",
                    "account_id": "acct-1",
                    "channel": "Mobile",
                    "card_type": "Visa",
                    "purchase_id": "p2",
                "device_id": "device-zip-1",
                "server_timestamp": "2025-07-01T00:02:00Z",
                "pan_first_six": "111111",
                "pan_last_four": "1111",
                "zip_code": "10002",
                "error_code": "DECLINED",
                "funding_source": "New",
                "merchant_reference": "m2",
                "total_value": "11.00",
            },
                {
                    "brand": "AGENCY_2",
                    "account_id": "acct-2",
                    "channel": "Web",
                    "card_type": "Visa",
                    "purchase_id": "p3",
                "device_id": "device-zip-1",
                "server_timestamp": "2025-07-01T00:04:00Z",
                "pan_first_six": "111111",
                "pan_last_four": "1111",
                "zip_code": "10003",
                "error_code": "DECLINED",
                "funding_source": "VaultReuse",
                "merchant_reference": "m3",
                "total_value": "12.00",
            },
                {
                    "brand": "AGENCY_2",
                    "account_id": "acct-3",
                    "channel": "POS",
                    "card_type": "Visa",
                    "purchase_id": "p4",
                "device_id": "device-zip-1",
                "server_timestamp": "2025-07-01T00:06:00Z",
                "pan_first_six": "111111",
                "pan_last_four": "1111",
                "zip_code": "10004",
                "error_code": "",
                "funding_source": "New",
                "merchant_reference": "m4",
                "total_value": "13.00",
            },
                {
                    "brand": "AGENCY_2",
                    "account_id": "acct-4",
                    "channel": "Mobile",
                    "card_type": "MasterCard",
                    "purchase_id": "p5",
                "device_id": "device-zip-1",
                "server_timestamp": "2025-07-01T00:08:00Z",
                "pan_first_six": "222222",
                "pan_last_four": "2222",
                "zip_code": "10005",
                "error_code": "",
                "funding_source": "New",
                "merchant_reference": "m5",
                "total_value": "14.00",
            },
                {
                    "brand": "AGENCY_2",
                    "account_id": "acct-5",
                    "channel": "Mobile",
                    "card_type": "Amex",
                    "purchase_id": "p6",
                "device_id": "device-zip-1",
                "server_timestamp": "2025-07-01T00:09:00Z",
                "pan_first_six": "333333",
                "pan_last_four": "3333",
                "zip_code": "10006",
                "error_code": "",
                "funding_source": "VaultReuse",
                "merchant_reference": "m6",
                "total_value": "15.00",
            },
                {
                    "brand": "AGENCY_2",
                    "account_id": "acct-6",
                    "channel": "Web",
                    "card_type": "Visa",
                    "purchase_id": "p7",
                "device_id": "device-zip-1",
                "server_timestamp": "2025-07-01T00:10:00Z",
                "pan_first_six": "444444",
                "pan_last_four": "4444",
                "zip_code": "10007",
                "error_code": "",
                "funding_source": "VaultReuse",
                "merchant_reference": "m7",
                "total_value": "16.00",
            },
                {
                    "brand": "AGENCY_2",
                    "account_id": "acct-7",
                    "channel": "POS",
                    "card_type": "MasterCard",
                    "purchase_id": "p8",
                "device_id": "device-zip-1",
                "server_timestamp": "2025-07-01T00:11:00Z",
                "pan_first_six": "555555",
                "pan_last_four": "5555",
                "zip_code": "10008",
                "error_code": "",
                "funding_source": "VaultReuse",
                "merchant_reference": "m8",
                "total_value": "17.00",
            },
        ]
    ).to_csv(input_path, index=False)

    symetry_upload.write_uc3_feature_matrix_csv(input_path, output_path)
    df = pd.read_csv(output_path)

    fourth = df.iloc[3]
    eighth = df.iloc[7]

    assert fourth["eventType"] == "retail_ticket_purchase"
    assert fourth["failed_txns_device_1h"] == 3
    assert fourth["failed_txns_device_24h"] == 3
    assert fourth["fail_then_success_flag"] == 1
    assert fourth["same_card_multi_zip_24h"] == 1
    assert fourth["same_account_multi_zip_24h"] == 0
    assert fourth["unique_zips_device_1h"] == 4
    assert fourth["unique_zips_device_24h"] == 4
    assert fourth["unique_cards_device_24h"] == 1
    assert fourth["unique_cards_device_30d"] == 1
    assert fourth["unique_zips_card_1h"] == 4
    assert fourth["new_cards_device_10m"] == 1
    assert fourth["new_cards_device_24h"] == 1
    assert fourth["card_add_rate_7d"] == pytest.approx(1.0)
    assert fourth["zip_change_count_10m"] == 3
    assert fourth["zip_change_count_24h"] == 3
    assert fourth["zip_velocity_1h"] == pytest.approx(4 / 60, rel=1e-5)
    assert fourth["unique_zips_card_24h"] == 4
    assert fourth["unique_cards_per_zip_24h"] == 1
    assert fourth["unique_accounts_24h"] == 3
    assert fourth["unique_accounts_30d"] == 3
    assert fourth["decline_rate_24h"] == pytest.approx(0.75)
    assert fourth["rolling_decline_count"] == 3
    assert fourth["new_card_fail_ratio_24h"] == pytest.approx(2 / 3, rel=1e-6)
    assert fourth["seconds_since_prev_zip_change"] == 120.0
    assert fourth["seconds_since_prev_event"] == 120.0
    assert fourth["max_unique_zips_any_hour"] == 4
    assert fourth["card_type_Visa"] == 1
    assert fourth["channel_pos"] == 1

    assert eighth["unique_zips_device_10m"] == 7
    assert eighth["unique_zips_device_1h"] == 8
    assert eighth["unique_zips_device_12h"] == 8
    assert eighth["unique_zips_device_24h"] == 8
    assert eighth["unique_zips_device_7d"] == 8
    assert eighth["cumulative_unique_zips"] == 8
    assert eighth["unique_cards_device_24h"] == 5
    assert eighth["unique_accounts_30d"] == 7
    assert eighth["zip_velocity_10m"] == pytest.approx(0.7)
    assert eighth["zip_velocity_1h"] == pytest.approx(8 / 60, rel=1e-5)
    assert eighth["merchant_zip_diversity_24h"] == 1
    assert eighth["merchant_account_diversity_24h"] == 1
    assert eighth["card_type_MasterCard"] == 1
    assert eighth["channel_pos"] == 1
    assert eighth["pattern_zip_velocity_low"] == 1
    assert eighth["pattern_zip_velocity_high"] == 0


def test_write_uc4_feature_matrix_csv_builds_card_level_behavior_features(
    tmp_path: Path,
) -> None:
    input_path = tmp_path / "uc4_input.csv"
    uc1_input_path = tmp_path / "uc1_feature_matrix.csv"
    output_path = tmp_path / "uc4_feature_matrix.csv"

    pd.DataFrame(
        [
            {
                "brand": "AGENCY_1",
                "account_id": "acct-1",
                "device_id": "device-1",
                "server_timestamp": "2025-07-01T00:00:00Z",
                "pan_first_six": "111111",
                "pan_last_four": "1111",
                "zip_code": "10001",
                "funding_source": "New",
                "total_value": "10.00",
                "error_code": "",
                "merchant_reference": "m1",
            },
            {
                "brand": "AGENCY_1",
                "account_id": "acct-1",
                "device_id": "device-2",
                "server_timestamp": "2025-07-01T00:10:00Z",
                "pan_first_six": "111111",
                "pan_last_four": "1111",
                "zip_code": "10002",
                "funding_source": "ApplePay",
                "total_value": "20.00",
                "error_code": "DECLINED",
                "merchant_reference": "m2",
            },
            {
                "brand": "AGENCY_2",
                "account_id": "acct-2",
                "device_id": "device-2",
                "server_timestamp": "2025-07-01T00:20:00Z",
                "pan_first_six": "111111",
                "pan_last_four": "1111",
                "zip_code": "10003",
                "funding_source": "VaultReuse",
                "total_value": "30.00",
                "error_code": "",
                "merchant_reference": "m3",
            },
            {
                "brand": "AGENCY_2",
                "account_id": "acct-3",
                "device_id": "device-3",
                "server_timestamp": "2025-07-03T00:00:00Z",
                "pan_first_six": "111111",
                "pan_last_four": "1111",
                "zip_code": "10004",
                "funding_source": "New",
                "total_value": "40.00",
                "error_code": "DECLINED",
                "merchant_reference": "m4",
            },
        ]
    ).to_csv(input_path, index=False)

    pd.DataFrame(
        [
            {
                "deviceId": "device-2",
                "cards_per_device_1h": 3,
                "cards_per_device_24h": 3,
            }
        ]
    ).to_csv(uc1_input_path, index=False)

    symetry_upload.write_uc4_feature_matrix_csv(
        input_path,
        output_path,
        uc1_input_path,
    )
    df = pd.read_csv(output_path)

    assert len(df) == 1
    row = df.iloc[0]

    assert row["cardTokenUc4"] == "111111:1111"
    assert row["observedDays"] == 2
    assert row["txnCount"] == 4
    assert row["txnCount24hPeak"] == 3
    assert row["txnCount7dPeak"] == 4
    assert row["devicesPerCard24h"] == 2
    assert row["devicesPerCard7d"] == 3
    assert row["devicesPerCard30d"] == 3
    assert row["accountsPerCard24h"] == 2
    assert row["accountsPerCard7d"] == 3
    assert row["accountsPerCard30d"] == 3
    assert row["zipsPerCard24h"] == 3
    assert row["zipsPerCard7d"] == 4
    assert row["fundingSourcesPerCard30d"] == 3
    assert row["declinedTxns24hPeak"] == 1
    assert row["declineRate24hPeak"] == pytest.approx(1.0)
    assert row["newDevices7dPeak"] == 3
    assert row["newAccounts30d"] == 3
    assert row["simultaneousDevices1h"] == 2
    assert row["secondsSincePrevDeviceChangeMin"] == pytest.approx(600.0)
    assert row["secondsSincePrevAccountChangeMin"] == pytest.approx(600.0)
    assert row["secondsSincePrevZipChangeMin"] == pytest.approx(600.0)
    assert row["accountAddRate30d"] == pytest.approx(1.0)
    assert row["amountMean"] == pytest.approx(25.0)
    assert row["amountMax"] == pytest.approx(40.0)
    assert row["card_on_flagged_device"] == 1


def test_write_uc4_event_feature_matrix_csv_builds_causal_event_features(
    tmp_path: Path,
) -> None:
    input_path = tmp_path / "uc4_event_input.csv"
    uc1_event_path = tmp_path / "uc1_event_matrix.csv"
    output_path = tmp_path / "uc4_event_matrix.csv"

    pd.DataFrame(
        [
            {
                "brand": "AGENCY_2",
                "account_id": "acct-1",
                "device_id": "device-1",
                "server_timestamp": "2025-07-01T00:00:00Z",
                "pan_first_six": "111111",
                "pan_last_four": "1111",
                "zip_code": "10001",
                "funding_source": "New",
                "total_value": "10.00",
                "merchant_reference": "m1",
                "purchase_id": "p1",
                "error_code": "",
            },
            {
                "brand": "AGENCY_2",
                "account_id": "acct-2",
                "device_id": "device-2",
                "server_timestamp": "2025-07-01T00:10:00Z",
                "pan_first_six": "111111",
                "pan_last_four": "1111",
                "zip_code": "10001",
                "funding_source": "ApplePay",
                "total_value": "20.00",
                "merchant_reference": "m2",
                "purchase_id": "p2",
                "error_code": "DECLINED",
            },
            {
                "brand": "AGENCY_2",
                "account_id": "acct-2",
                "device_id": "device-2",
                "server_timestamp": "2025-07-01T00:20:00Z",
                "pan_first_six": "111111",
                "pan_last_four": "1111",
                "zip_code": "10001",
                "funding_source": "VaultReuse",
                "total_value": "30.00",
                "merchant_reference": "m3",
                "purchase_id": "p3",
                "error_code": "",
            },
            {
                "brand": "AGENCY_2",
                "account_id": "acct-4",
                "device_id": "device-4",
                "server_timestamp": "2025-07-01T00:30:00Z",
                "pan_first_six": "111111",
                "pan_last_four": "1111",
                "zip_code": "10002",
                "funding_source": "New",
                "total_value": "40.00",
                "merchant_reference": "m4",
                "purchase_id": "p4",
                "error_code": "",
            },
            {
                "brand": "AGENCY_2",
                "account_id": "acct-3",
                "device_id": "device-3",
                "server_timestamp": "2025-07-03T00:00:00Z",
                "pan_first_six": "111111",
                "pan_last_four": "1111",
                "zip_code": "10001",
                "funding_source": "New",
                "total_value": "50.00",
                "merchant_reference": "m5",
                "purchase_id": "p5",
                "error_code": "",
            },
        ]
    ).to_csv(input_path, index=False)

    pd.DataFrame(
        [
            {
                "purchaseId": "p2",
                "pattern_cards_per_device_low": 1,
                "pattern_cards_per_device_high": 0,
            },
            {
                "purchaseId": "p5",
                "pattern_cards_per_device_low": 0,
                "pattern_cards_per_device_high": 0,
            },
        ]
    ).to_csv(uc1_event_path, index=False)

    symetry_upload.write_uc4_event_feature_matrix_csv(
        input_path,
        output_path,
        uc1_event_path,
    )
    df = pd.read_csv(output_path)

    assert len(df) == 5

    second = df.loc[df["purchaseId"] == "p2"].iloc[0]
    fourth = df.loc[df["purchaseId"] == "p4"].iloc[0]
    fifth = df.loc[df["purchaseId"] == "p5"].iloc[0]

    assert second["cardTokenUc4"] == "111111:1111:10001"
    assert second["physicalCardToken"] == "111111:1111"
    assert second["devices_per_card_24h"] == 2
    assert second["devices_per_card_7d"] == 2
    assert second["devices_per_card_30d"] == 2
    assert second["accounts_per_card_7d"] == 2
    assert second["simultaneous_devices"] == 2
    assert second["device_add_rate"] == pytest.approx(1.0)
    assert second["card_on_flagged_device"] == 1
    assert second["txns_per_card_24h"] == 2
    assert second["unique_merchants_card_24h"] == 2
    assert second["failed_txns_card_24h"] == 1
    assert second["decline_rate_card_24h"] == pytest.approx(0.5)
    assert second["seconds_since_prev_card_event"] == pytest.approx(600.0)
    assert second["seconds_since_prev_new_device"] == pytest.approx(600.0)
    assert second["max_devices_any_hour_24h"] == 2
    assert second["physical_card_devices_24h"] == 2
    assert second["physical_card_zips_24h"] == 1
    assert second["same_physical_card_multi_zip_24h"] == 0

    assert fourth["cardTokenUc4"] == "111111:1111:10002"
    assert fourth["devices_per_card_24h"] == 1
    assert fourth["physical_card_devices_24h"] == 3
    assert fourth["physical_card_zips_24h"] == 2
    assert fourth["same_physical_card_multi_zip_24h"] == 1

    assert fifth["devices_per_card_24h"] == 1
    assert fifth["devices_per_card_7d"] == 3
    assert fifth["devices_per_card_30d"] == 3
    assert fifth["accounts_per_card_30d"] == 3
    assert fifth["card_on_flagged_device"] == 1
    assert fifth["txns_per_card_7d"] == 4
    assert fifth["physical_card_devices_30d"] == 4
    assert fifth["physical_card_zips_30d"] == 2
