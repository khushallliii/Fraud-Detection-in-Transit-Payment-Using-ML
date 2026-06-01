#!/usr/bin/env python3
"""Export the live UC3 model inventory into a CSV file."""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path

import pymetry
import pymetry.project as pym_project
from pymetry.utilities.utils import execute_rest_call


def _project_base_url(project_id: str) -> str:
    return (
        pymetry.conf["server"]
        + "/symetry/rest/"
        + pymetry.conf["sym_key_id"]
        + "/projects/"
        + project_id
    )


def _get_model_info(project_id: str, model_id: str) -> dict:
    return execute_rest_call(
        "GET",
        _project_base_url(project_id) + f"/models/{model_id}",
    ).json


def _score_column_from_model_info(model_info: dict) -> str:
    info = model_info["values"].get("modelInfo")
    if info is None:
        info = model_info["values"].get("modelInfoResponse", {})
    score_info = info.get("scoreInfo") or []
    if score_info:
        return score_info[0]
    predict_info = info.get("predictInfo") or []
    return next((candidate for candidate in predict_info if candidate.endswith("score")), "")


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    summary_json_path = repo_root / "results" / "uc3_event_based" / "uc3_model_build_summary.json"
    output_csv_path = repo_root / "results" / "uc3_event_based" / "uc3_sml_model_inventory.csv"

    if not summary_json_path.exists():
        raise FileNotFoundError(f"Missing build summary: {summary_json_path}")

    build_summary = json.loads(summary_json_path.read_text())

    pymetry.init_conf(
        {
            "SERVER": os.environ.get(
                "SML_SERVER",
                "http://sml-server-2121609767.us-west-2.elb.amazonaws.com",
            ),
            "SYM_KEY_ID": os.environ.get("SYM_KEY_ID", "pjebarathinam"),
            "SYM_SECRET_KEY": os.environ["SYM_SECRET_KEY"],
        }
    )

    project_id = build_summary["project_id"]
    sml_info = pym_project.get_project_info(project_id).json["values"]["smlInfo"]
    live_models = set(sml_info.get("modelsList", []))

    output_csv_path.parent.mkdir(parents=True, exist_ok=True)
    with output_csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "project_id",
                "model_id",
                "algo",
                "job_status",
                "model_present_in_sml",
                "score_column",
                "feature_count",
                "features",
                "extra_parameters",
            ],
        )
        writer.writeheader()
        for model in build_summary["models"]:
            score_column = _score_column_from_model_info(
                _get_model_info(project_id, model["model_id"])
            )
            writer.writerow(
                {
                    "project_id": project_id,
                    "model_id": model["model_id"],
                    "algo": model["algo"],
                    "job_status": model["job_status"],
                    "model_present_in_sml": model["model_id"] in live_models,
                    "score_column": score_column,
                    "feature_count": len(model["features"]),
                    "features": ",".join(model["features"]),
                    "extra_parameters": json.dumps(model["extra_parameters"], sort_keys=True),
                }
            )

    print(output_csv_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
