#!/usr/bin/env python3
"""Download actual scored UC3 event results into per-model and consolidated CSV files."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def _progress_logger(event: dict[str, object]) -> None:
    stage = event.get("stage")
    if stage == "subset_written":
        print(
            json.dumps(
                {
                    "stage": stage,
                    "flagged_rows": event.get("flagged_rows"),
                    "total_rows": event.get("total_rows"),
                    "output_csv_path": event.get("output_csv_path"),
                }
            ),
            file=sys.stderr,
            flush=True,
        )
    elif stage == "scoring":
        print(
            json.dumps(
                {
                    "stage": stage,
                    "chunk_index": event.get("chunk_index"),
                    "processed_rows": event.get("processed_rows"),
                    "chunk_rows": event.get("chunk_rows"),
                }
            ),
            file=sys.stderr,
            flush=True,
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Score the live UC3 SML models and write scored per-model plus consolidated event result files.",
    )
    parser.add_argument(
        "--project-id",
        default="uc3-event-feature-matrix-20260413",
        help="SymetryML project id to score.",
    )
    parser.add_argument(
        "--server",
        default="http://sml-server-2121609767.us-west-2.elb.amazonaws.com",
        help="SymetryML server URL.",
    )
    parser.add_argument(
        "--key-id",
        default="pjebarathinam",
        help="SymetryML key id.",
    )
    parser.add_argument(
        "--secret-key",
        default=os.environ.get("SYM_SECRET_KEY"),
        required=os.environ.get("SYM_SECRET_KEY") is None,
        help="SymetryML secret key. Defaults to the SYM_SECRET_KEY environment variable.",
    )
    parser.add_argument(
        "--csv-path",
        default="results/uc3_event_based/uc3_event_feature_matrix.csv",
        help="Path to the UC3 event feature matrix CSV.",
    )
    parser.add_argument(
        "--per-model-output-dir",
        default="results/uc3_event_based/sml_downloads",
        help="Directory where one CSV per UC3 model will be written.",
    )
    parser.add_argument(
        "--consolidated-csv-path",
        default="results/uc3_event_based/uc3_consolidated_sml_results.csv",
        help="Path for the consolidated UC3 CSV output.",
    )
    parser.add_argument(
        "--consolidated-json-path",
        default="results/uc3_event_based/uc3_consolidated_sml_results.json",
        help="Path for the consolidated UC3 JSON output.",
    )
    parser.add_argument(
        "--top-k-per-model",
        type=int,
        default=500,
        help="How many top rows to keep per model before consolidation.",
    )
    parser.add_argument(
        "--consolidated-top-n",
        type=int,
        default=250,
        help="How many rows to keep in the consolidated export.",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=20000,
        help="CSV chunk size used while scoring.",
    )
    parser.add_argument(
        "--flagged-subset-csv-path",
        default="results/uc3_event_based/uc3_event_feature_matrix_ruleflagged.csv",
        help="Path where the UC3 LOW/HIGH flagged subset CSV will be written.",
    )
    parser.add_argument(
        "--score-scope",
        choices=("flagged", "full"),
        default="flagged",
        help="Whether to score only the LOW/HIGH flagged subset or the full UC3 population.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(repo_root / "src"))

    from fraud_detection_lab import run_uc3_result_download_workflow

    result = run_uc3_result_download_workflow(
        project_id=args.project_id,
        server=args.server,
        key_id=args.key_id,
        secret_key=args.secret_key,
        csv_path=repo_root / args.csv_path,
        per_model_output_dir=repo_root / args.per_model_output_dir,
        consolidated_csv_path=repo_root / args.consolidated_csv_path,
        consolidated_json_path=repo_root / args.consolidated_json_path,
        top_k_per_model=args.top_k_per_model,
        consolidated_top_n=args.consolidated_top_n,
        chunk_size=args.chunk_size,
        flagged_subset_csv_path=repo_root / args.flagged_subset_csv_path,
        flagged_only=args.score_scope == "flagged",
        progress_callback=_progress_logger,
    )

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
