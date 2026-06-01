"""UC1 event-level anomaly modeling workflow for SymetryML."""

from __future__ import annotations

from dataclasses import dataclass
import heapq
import json
import time
from pathlib import Path

import pandas as pd
import pymetry
import pymetry.project as pym_project
import pymetry.utilities.jobs as pym_jobs
from pymetry.utilities.utils import execute_rest_call, pandas_df_to_sml_json

from fraud_detection_lab.symetry_upload import init_sml


UC1_EVENT_ID_COLUMNS = [
    "purchaseId",
    "deviceId",
    "utcTime",
]

UC1_EVENT_CONTEXT_COLUMNS = [
    "purchaseId",
    "deviceId",
    "utcTime",
    "accountId",
    "eventType",
    "fundingSource",
    "merchantReference",
    "totalValue",
    "pattern_cards_per_device_low",
    "pattern_cards_per_device_high",
]

UC1_EVENT_OUTPUT_FEATURE_COLUMNS = [
    "cards_per_device_1h",
    "cards_per_device_24h",
    "cards_per_device_7d",
    "cards_per_device_30d",
    "unique_new_cards_10m",
    "unique_new_cards_1h",
    "unique_new_cards_24h",
    "inter_arrival_rate",
    "rolling_decline_count",
    "failed_txns_device_24h",
    "decline_rate_24h",
    "card_bin_diversity_7d",
    "card_add_rate",
    "cumulative_unique_cards",
    "unique_accounts_30d",
    "cardsInTransaction",
    "nbTickets",
    "nbProducts",
]


@dataclass(frozen=True)
class UC1ModelSpec:
    model_id: str
    algo: str
    features: tuple[str, ...]
    extra_parameters: dict[str, str] | None = None
    svdreduce: bool = False


UC1_MODEL_SPECS: tuple[UC1ModelSpec, ...] = (
    UC1ModelSpec(
        model_id="UC1_OOSPCA_CORE13",
        algo="oospca",
        features=(
            "cards_per_device_1h",
            "cards_per_device_24h",
            "cards_per_device_7d",
            "cards_per_device_30d",
            "unique_new_cards_10m",
            "unique_new_cards_1h",
            "unique_new_cards_24h",
            "inter_arrival_rate",
            "rolling_decline_count",
            "failed_txns_device_24h",
            "decline_rate_24h",
            "card_bin_diversity_7d",
            "card_add_rate",
        ),
    ),
    UC1ModelSpec(
        model_id="UC1_OOSPCA_RESEARCH12",
        algo="oospca",
        features=(
            "cards_per_device_1h",
            "cards_per_device_24h",
            "cards_per_device_7d",
            "cards_per_device_30d",
            "unique_new_cards_24h",
            "inter_arrival_rate",
            "rolling_decline_count",
            "decline_rate_24h",
            "card_bin_diversity_7d",
            "card_add_rate",
            "cumulative_unique_cards",
            "unique_accounts_30d",
        ),
    ),
    UC1ModelSpec(
        model_id="UC1_OOSPCA_TXN17",
        algo="oospca",
        features=(
            "cards_per_device_1h",
            "cards_per_device_24h",
            "cards_per_device_7d",
            "cards_per_device_30d",
            "unique_new_cards_10m",
            "unique_new_cards_24h",
            "inter_arrival_rate",
            "rolling_decline_count",
            "decline_rate_24h",
            "card_bin_diversity_7d",
            "card_add_rate",
            "cardsInTransaction",
            "nbTickets",
            "nbProducts",
            "totalValue",
            "cumulative_unique_cards",
            "unique_accounts_30d",
        ),
    ),
    UC1ModelSpec(
        model_id="UC1_REPCA_CORE13",
        algo="repca",
        features=(
            "cards_per_device_1h",
            "cards_per_device_24h",
            "cards_per_device_7d",
            "cards_per_device_30d",
            "unique_new_cards_10m",
            "unique_new_cards_1h",
            "unique_new_cards_24h",
            "inter_arrival_rate",
            "rolling_decline_count",
            "failed_txns_device_24h",
            "decline_rate_24h",
            "card_bin_diversity_7d",
            "card_add_rate",
        ),
    ),
    UC1ModelSpec(
        model_id="UC1_REPCA_RESEARCH12",
        algo="repca",
        features=(
            "cards_per_device_1h",
            "cards_per_device_24h",
            "cards_per_device_7d",
            "cards_per_device_30d",
            "unique_new_cards_24h",
            "inter_arrival_rate",
            "rolling_decline_count",
            "decline_rate_24h",
            "card_bin_diversity_7d",
            "card_add_rate",
            "cumulative_unique_cards",
            "unique_accounts_30d",
        ),
    ),
    UC1ModelSpec(
        model_id="UC1_REPCA_TXN17",
        algo="repca",
        features=(
            "cards_per_device_1h",
            "cards_per_device_24h",
            "cards_per_device_7d",
            "cards_per_device_30d",
            "unique_new_cards_10m",
            "unique_new_cards_24h",
            "inter_arrival_rate",
            "rolling_decline_count",
            "decline_rate_24h",
            "card_bin_diversity_7d",
            "card_add_rate",
            "cardsInTransaction",
            "nbTickets",
            "nbProducts",
            "totalValue",
            "cumulative_unique_cards",
            "unique_accounts_30d",
        ),
    ),
    UC1ModelSpec(
        model_id="UC1_HBA_CORE13",
        algo="hba",
        features=(
            "cards_per_device_1h",
            "cards_per_device_24h",
            "cards_per_device_7d",
            "cards_per_device_30d",
            "unique_new_cards_10m",
            "unique_new_cards_1h",
            "unique_new_cards_24h",
            "inter_arrival_rate",
            "rolling_decline_count",
            "failed_txns_device_24h",
            "decline_rate_24h",
            "card_bin_diversity_7d",
            "card_add_rate",
        ),
    ),
    UC1ModelSpec(
        model_id="UC1_HBA_RESEARCH12",
        algo="hba",
        features=(
            "cards_per_device_1h",
            "cards_per_device_24h",
            "cards_per_device_7d",
            "cards_per_device_30d",
            "unique_new_cards_24h",
            "inter_arrival_rate",
            "rolling_decline_count",
            "decline_rate_24h",
            "card_bin_diversity_7d",
            "card_add_rate",
            "cumulative_unique_cards",
            "unique_accounts_30d",
        ),
    ),
    UC1ModelSpec(
        model_id="UC1_ECOD_CORE13",
        algo="ecod",
        features=(
            "cards_per_device_1h",
            "cards_per_device_24h",
            "cards_per_device_7d",
            "cards_per_device_30d",
            "unique_new_cards_10m",
            "unique_new_cards_1h",
            "unique_new_cards_24h",
            "inter_arrival_rate",
            "rolling_decline_count",
            "failed_txns_device_24h",
            "decline_rate_24h",
            "card_bin_diversity_7d",
            "card_add_rate",
        ),
        extra_parameters={"use_skewness": "true", "desired_prob_feats": "0.01"},
    ),
    UC1ModelSpec(
        model_id="UC1_ECOD_RESEARCH12",
        algo="ecod",
        features=(
            "cards_per_device_1h",
            "cards_per_device_24h",
            "cards_per_device_7d",
            "cards_per_device_30d",
            "unique_new_cards_24h",
            "inter_arrival_rate",
            "rolling_decline_count",
            "decline_rate_24h",
            "card_bin_diversity_7d",
            "card_add_rate",
            "cumulative_unique_cards",
            "unique_accounts_30d",
        ),
        extra_parameters={"use_skewness": "true", "desired_prob_feats": "0.01"},
    ),
)


def _ml_context_for_features(
    features: tuple[str, ...],
    extra_parameters: dict[str, str] | None = None,
) -> dict[str, object]:
    context: dict[str, object] = {
        "targets": [],
        "inputAttributes": [],
        "inputAttributeNames": list(features),
        "targetAttributeNames": [],
    }
    if extra_parameters:
        context["extraParameters"] = extra_parameters
    return context


def _extract_job_id(response) -> str | None:
    return response.headers.get("sym-job-id")


def _project_base_url(project_id: str) -> str:
    return (
        pymetry.conf["server"]
        + "/symetry/rest/"
        + pymetry.conf["sym_key_id"]
        + "/projects/"
        + project_id
    )


def _build_model(project_id: str, spec: UC1ModelSpec):
    return execute_rest_call(
        "POST",
        _project_base_url(project_id)
        + f"/build?algo={spec.algo}&modelid={spec.model_id}"
        + f"&svdreduce={'true' if spec.svdreduce else 'false'}",
        ml_context=_ml_context_for_features(spec.features, spec.extra_parameters),
    )


def _delete_model(project_id: str, model_id: str):
    return execute_rest_call(
        "DELETE",
        _project_base_url(project_id) + f"/models/{model_id}",
    )


def _get_model_info(project_id: str, model_id: str):
    return execute_rest_call(
        "GET",
        _project_base_url(project_id) + f"/models/{model_id}",
    )


def _predict_df(project_id: str, model_id: str, sml_dataframe: str):
    return execute_rest_call(
        "POST",
        _project_base_url(project_id) + f"/predict/{model_id}",
        dataframestr=sml_dataframe,
    )


def wait_for_sml_job(
    response,
    *,
    poll_interval_seconds: int = 5,
    timeout_seconds: int = 1800,
) -> dict:
    """Wait for an async SML job to finish and return the terminal payload."""
    job_id = _extract_job_id(response)
    if job_id is None:
        return response.json

    started = time.time()
    while True:
        payload = pym_jobs.get_job_status(job_id).json
        status = payload.get("statusCode")
        if status == "OK":
            return payload
        if status not in {"ACCEPTED", "NOT_FOUND"}:
            raise RuntimeError(f"SML job {job_id} failed: {payload}")
        if time.time() - started > timeout_seconds:
            raise TimeoutError(f"SML job {job_id} timed out after {timeout_seconds}s")
        time.sleep(poll_interval_seconds)


def delete_models_if_present(project_id: str, model_ids: list[str]) -> None:
    """Delete the requested models when they already exist."""
    info = pym_project.get_project_info(project_id).json["values"]["smlInfo"]
    existing = set(info.get("modelsList", []))
    for model_id in model_ids:
        if model_id in existing:
            _delete_model(project_id, model_id)


def build_uc1_model_suite(
    *,
    project_id: str,
    server: str,
    key_id: str,
    secret_key: str,
    specs: tuple[UC1ModelSpec, ...] = UC1_MODEL_SPECS,
    delete_existing: bool = True,
) -> list[dict[str, object]]:
    """Build the UC1 SML anomaly suite and return the build results."""
    init_sml(server, key_id, secret_key)
    if delete_existing:
        delete_models_if_present(project_id, [spec.model_id for spec in specs])

    results: list[dict[str, object]] = []
    for spec in specs:
        response = _build_model(
            project_id,
            spec,
        )
        terminal = wait_for_sml_job(response)
        model_info = _get_model_info(project_id, spec.model_id).json
        results.append(
            {
                "model_id": spec.model_id,
                "algo": spec.algo,
                "features": list(spec.features),
                "svdreduce": spec.svdreduce,
                "extra_parameters": spec.extra_parameters or {},
                "build_response": response.json,
                "job_result": terminal,
                "model_info": model_info,
            }
        )
    return results


def _score_column_from_model_info(model_info: dict) -> str:
    info = model_info["values"].get("modelInfo")
    if info is None:
        info = model_info["values"]["modelInfoResponse"]
    score_info = info.get("scoreInfo") or []
    if score_info:
        return score_info[0]
    predict_info = info.get("predictInfo") or []
    for candidate in predict_info:
        if candidate.endswith("score"):
            return candidate
    raise RuntimeError(f"Could not determine score column from model info: {info}")


def _numeric_prediction_frame(
    dataframe: pd.DataFrame,
    columns: tuple[str, ...],
) -> str:
    return pandas_df_to_sml_json(
        dataframe.loc[:, list(columns)],
        ["C"] * len(columns),
    )


def score_uc1_model_suite(
    *,
    project_id: str,
    server: str,
    key_id: str,
    secret_key: str,
    csv_path: str | Path,
    specs: tuple[UC1ModelSpec, ...] = UC1_MODEL_SPECS,
    chunk_size: int = 20000,
    top_k_per_model: int = 250,
) -> tuple[pd.DataFrame, list[dict[str, object]]]:
    """Score the full UC1 event matrix and keep the top rows per model."""
    init_sml(server, key_id, secret_key)

    score_columns: dict[str, str] = {}
    for spec in specs:
        model_info = _get_model_info(project_id, spec.model_id).json
        score_columns[spec.model_id] = _score_column_from_model_info(model_info)

    heaps: dict[str, list[tuple[float, int, dict[str, object]]]] = {
        spec.model_id: [] for spec in specs
    }
    serial = 0

    required_columns = sorted(
        {
            *UC1_EVENT_CONTEXT_COLUMNS,
            *UC1_EVENT_OUTPUT_FEATURE_COLUMNS,
            *(column for spec in specs for column in spec.features),
        }
    )

    for chunk in pd.read_csv(csv_path, usecols=required_columns, chunksize=chunk_size):
        for spec in specs:
            response = _predict_df(
                project_id,
                spec.model_id,
                _numeric_prediction_frame(chunk, spec.features),
            )
            predictions = response.json["values"]["KSVSMap"]["values"]
            score_column = score_columns[spec.model_id]

            for row_idx, prediction in enumerate(predictions):
                score = float(prediction[score_column])
                row = {
                    "model_id": spec.model_id,
                    "score_column": score_column,
                    "score": score,
                    **chunk.iloc[row_idx][required_columns].to_dict(),
                }
                heap = heaps[spec.model_id]
                entry = (score, serial, row)
                serial += 1
                if len(heap) < top_k_per_model:
                    heapq.heappush(heap, entry)
                elif score > heap[0][0]:
                    heapq.heapreplace(heap, entry)

    top_frames: list[pd.DataFrame] = []
    toplists: list[dict[str, object]] = []
    for spec in specs:
        rows = [
            row
            for _, _, row in sorted(
                heaps[spec.model_id],
                key=lambda item: item[0],
                reverse=True,
            )
        ]
        model_frame = pd.DataFrame(rows)
        model_frame["model_rank"] = range(1, len(model_frame) + 1)
        top_frames.append(model_frame)
        toplists.append(
            {
                "model_id": spec.model_id,
                "algo": spec.algo,
                "score_column": score_columns[spec.model_id],
                "features": list(spec.features),
                "rows_kept": len(model_frame),
            }
        )

    return pd.concat(top_frames, ignore_index=True), toplists


def write_uc1_event_submission_report(
    *,
    top_predictions_df: pd.DataFrame,
    output_csv_path: str | Path,
    output_json_path: str | Path | None = None,
    top_n: int = 100,
) -> pd.DataFrame:
    """Aggregate model toplists into a ranked suspicious-event report."""
    grouped_rows: list[dict[str, object]] = []

    for _, group in top_predictions_df.groupby(UC1_EVENT_ID_COLUMNS, dropna=False):
        first = group.iloc[0]
        row: dict[str, object] = {
            "purchaseId": first["purchaseId"],
            "deviceId": first["deviceId"],
            "utcTime": int(first["utcTime"]),
            "accountId": first.get("accountId"),
            "eventType": first.get("eventType"),
            "fundingSource": first.get("fundingSource"),
            "merchantReference": first.get("merchantReference"),
            "totalValue": float(first["totalValue"]),
            "overlap_count": int(group["model_id"].nunique()),
            "model_list": ",".join(sorted(group["model_id"].astype(str).tolist())),
            "avg_rank": float(group["model_rank"].mean()),
            "pattern_cards_per_device_low": int(first["pattern_cards_per_device_low"]),
            "pattern_cards_per_device_high": int(first["pattern_cards_per_device_high"]),
        }

        for feature in UC1_EVENT_OUTPUT_FEATURE_COLUMNS:
            row[feature] = first[feature]

        for score_column in sorted(group["score_column"].unique()):
            score_values = pd.to_numeric(
                group.loc[group["score_column"] == score_column, "score"],
                errors="coerce",
            )
            row[f"best_{score_column}"] = float(score_values.max())

        row["candidate_score"] = (
            row["overlap_count"] * 1000.0
            - row["avg_rank"]
            + row["pattern_cards_per_device_high"] * 25.0
            + row["pattern_cards_per_device_low"] * 10.0
        )
        grouped_rows.append(row)

    report_df = pd.DataFrame(grouped_rows)
    report_df = report_df.sort_values(
        ["overlap_count", "candidate_score", "avg_rank"],
        ascending=[False, False, True],
        kind="mergesort",
    ).head(top_n)

    output_path = Path(output_csv_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    report_df.to_csv(output_path, index=False)

    if output_json_path is not None:
        json_path = Path(output_json_path)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(report_df.to_dict(orient="records"), indent=2),
            encoding="utf-8",
        )

    return report_df


def run_uc1_event_model_workflow(
    *,
    project_id: str,
    server: str,
    key_id: str,
    secret_key: str,
    csv_path: str | Path,
    output_csv_path: str | Path,
    output_json_path: str | Path | None = None,
    top_n: int = 100,
    top_k_per_model: int = 250,
    chunk_size: int = 20000,
    specs: tuple[UC1ModelSpec, ...] = UC1_MODEL_SPECS,
) -> dict[str, object]:
    """Build the UC1 model suite, score the full matrix, and write the report."""
    build_results = build_uc1_model_suite(
        project_id=project_id,
        server=server,
        key_id=key_id,
        secret_key=secret_key,
        specs=specs,
    )
    top_predictions_df, toplists = score_uc1_model_suite(
        project_id=project_id,
        server=server,
        key_id=key_id,
        secret_key=secret_key,
        csv_path=csv_path,
        specs=specs,
        chunk_size=chunk_size,
        top_k_per_model=top_k_per_model,
    )
    report_df = write_uc1_event_submission_report(
        top_predictions_df=top_predictions_df,
        output_csv_path=output_csv_path,
        output_json_path=output_json_path,
        top_n=top_n,
    )
    return {
        "build_results": build_results,
        "toplists": toplists,
        "report_rows": len(report_df),
        "output_csv_path": str(output_csv_path),
        "output_json_path": str(output_json_path) if output_json_path else None,
    }
