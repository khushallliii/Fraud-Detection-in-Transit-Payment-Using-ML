"""Build a consolidated UC1/UC3/UC4 professional report with figures."""

from __future__ import annotations

from collections import Counter
from html import escape
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
ASSETS = DOCS / "consolidated_uc1_uc3_uc4_report_assets"


UC_FILES = {
    "UC1": {
        "matrix": ROOT / "results/uc1_event_based/uc1_event_feature_matrix.csv",
        "flagged": ROOT / "results/uc1_event_based/uc1_event_feature_matrix_ruleflagged.csv",
        "results": ROOT / "results/uc1_event_based/uc1_event_consolidated_results.csv",
        "build": ROOT / "results/uc1_event_based/uc1_event_model_workflow_summary.json",
    },
    "UC3": {
        "matrix": ROOT / "results/uc3_event_based/uc3_event_feature_matrix.csv",
        "flagged": ROOT / "results/uc3_event_based/uc3_event_feature_matrix_ruleflagged.csv",
        "results": ROOT / "results/uc3_event_based/uc3_consolidated_sml_results.csv",
        "build": ROOT / "results/uc3_event_based/uc3_model_build_summary.json",
    },
    "UC4": {
        "matrix": ROOT / "results/uc4_event_based/uc4_event_feature_matrix.csv",
        "flagged": ROOT / "results/uc4_event_based/uc4_event_feature_matrix_ruleflagged.csv",
        "results": ROOT / "results/uc4_event_based/uc4_consolidated_sml_results_all_3610.csv",
        "high_conf": ROOT / "results/uc4_event_based/uc4_consolidated_sml_results.csv",
        "build": ROOT / "results/uc4_event_based/uc4_model_build_summary.json",
    },
}


COLORS = {
    "UC1": "#284b63",
    "UC3": "#b45f06",
    "UC4": "#3c6e47",
    "dark": "#222222",
    "mid": "#6b7280",
    "light": "#d9e2ec",
    "accent": "#9b2226",
}


def line_count(path: Path) -> int:
    with path.open("rb") as handle:
        return max(sum(1 for _ in handle) - 1, 0)


def pct(value: float, total: float) -> str:
    if total == 0:
        return "0.00%"
    return f"{(value / total) * 100:.4f}%"


def fmt_num(value: float | int, digits: int = 2) -> str:
    if pd.isna(value):
        return "n/a"
    if isinstance(value, int) or float(value).is_integer():
        return f"{int(value):,}"
    return f"{float(value):,.{digits}f}"


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def load_results() -> dict[str, pd.DataFrame]:
    return {uc: pd.read_csv(paths["results"]) for uc, paths in UC_FILES.items()}


def model_family_counts(df: pd.DataFrame) -> Counter[str]:
    counts: Counter[str] = Counter()
    for value in df.get("model_list", pd.Series(dtype=str)).dropna():
        for model in str(value).split(","):
            model = model.strip()
            if not model:
                continue
            family = "OOSPCA"
            if "_REPCA_" in model:
                family = "REPCA"
            elif "_HBA_" in model:
                family = "HBA"
            elif "_ECOD_" in model:
                family = "ECOD"
            counts[family] += 1
    return counts


def top_counts(df: pd.DataFrame, column: str, n: int = 8) -> pd.Series:
    if column not in df.columns:
        return pd.Series(dtype=int)
    return df[column].fillna("missing").astype(str).value_counts().head(n)


def save_bar(
    name: str,
    values: pd.Series,
    title: str,
    xlabel: str = "",
    color: str = COLORS["dark"],
    horizontal: bool = False,
) -> str:
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    if horizontal:
        values = values.sort_values()
        ax.barh(values.index.astype(str), values.values, color=color)
        ax.set_xlabel(xlabel)
    else:
        ax.bar(values.index.astype(str), values.values, color=color)
        ax.set_ylabel(xlabel)
        ax.tick_params(axis="x", rotation=25)
    ax.set_title(title, loc="left", fontweight="bold")
    ax.grid(axis="y" if not horizontal else "x", alpha=0.25)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    out = ASSETS / name
    fig.savefig(out, dpi=170)
    plt.close(fig)
    return rel(out)


def save_line_or_hist(name: str, data: pd.Series, title: str, xlabel: str, color: str) -> str:
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    clean = pd.to_numeric(data, errors="coerce").dropna()
    ax.hist(clean, bins=28, color=color, edgecolor="white")
    ax.set_title(title, loc="left", fontweight="bold")
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Rows")
    ax.grid(axis="y", alpha=0.25)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    out = ASSETS / name
    fig.savefig(out, dpi=170)
    plt.close(fig)
    return rel(out)


def save_grouped_metric_chart(results: dict[str, pd.DataFrame]) -> str:
    metrics = {
        "UC1 cards/device 24h": results["UC1"]["cards_per_device_24h"].mean(),
        "UC1 decline rate": results["UC1"]["decline_rate_24h"].mean() * 10,
        "UC3 zips/device 10m": results["UC3"]["unique_zips_device_10m"].mean(),
        "UC3 failed txns 1h": results["UC3"]["failed_txns_device_1h"].mean(),
        "UC4 devices/card 24h": results["UC4"]["devices_per_card_24h"].mean(),
        "UC4 txns/card 24h": results["UC4"]["txns_per_card_24h"].mean(),
    }
    values = pd.Series(metrics)
    return save_bar(
        "cross_use_case_behavioral_intensity.png",
        values,
        "Behavioral Intensity Indicators In Final Outputs",
        "Mean value; UC1 decline rate multiplied by 10 for readability",
        COLORS["accent"],
        horizontal=True,
    )


def describe_use_case(uc: str, df: pd.DataFrame, population: int, flagged: int) -> dict[str, str]:
    out = {
        "population": fmt_num(population),
        "flagged": fmt_num(flagged),
        "final": fmt_num(len(df)),
        "selection_rate": pct(len(df), population),
        "flagged_rate": pct(flagged, population),
        "overlap_mean": fmt_num(df["overlap_count"].mean()),
        "overlap_median": fmt_num(df["overlap_count"].median()),
        "overlap_max": fmt_num(df["overlap_count"].max()),
        "event_types": ", ".join(top_counts(df, "eventType", 5).index.tolist()),
        "funding": "; ".join(
            f"{idx}: {count:,}" for idx, count in top_counts(df, "fundingSource", 6).items()
        ),
    }
    if uc == "UC1":
        out.update(
            {
                "entity": "device-card concentration",
                "unique_primary": fmt_num(df["deviceId"].nunique()),
                "primary_label": "unique devices",
                "secondary": fmt_num(df["accountId"].nunique()),
                "secondary_label": "unique accounts",
                "feature_sentence": (
                    f"Mean cards per device in 24 hours is "
                    f"{fmt_num(df['cards_per_device_24h'].mean())}; "
                    f"mean rolling decline count is "
                    f"{fmt_num(df['rolling_decline_count'].mean())}; "
                    f"mean 24-hour decline rate is "
                    f"{fmt_num(df['decline_rate_24h'].mean(), 4)}."
                ),
                "rule_sentence": (
                    f"Pattern LOW appears on "
                    f"{int(df['pattern_cards_per_device_low'].sum()):,} rows and "
                    f"Pattern HIGH appears on "
                    f"{int(df['pattern_cards_per_device_high'].sum()):,} rows."
                ),
            }
        )
    elif uc == "UC3":
        out.update(
            {
                "entity": "device ZIP velocity",
                "unique_primary": fmt_num(df["deviceId"].nunique()),
                "primary_label": "unique devices",
                "secondary": fmt_num(df["zipCode"].nunique()),
                "secondary_label": "unique ZIP codes",
                "feature_sentence": (
                    f"Mean unique ZIPs per device in 10 minutes is "
                    f"{fmt_num(df['unique_zips_device_10m'].mean())}; "
                    f"mean failed transactions in 1 hour is "
                    f"{fmt_num(df['failed_txns_device_1h'].mean())}; "
                    f"median seconds since previous event is "
                    f"{fmt_num(df['seconds_since_prev_event'].median())}."
                ),
                "rule_sentence": (
                    f"LOW ZIP velocity appears on "
                    f"{int(df['pattern_zip_velocity_low'].sum()):,} rows and "
                    f"HIGH ZIP velocity appears on "
                    f"{int(df['pattern_zip_velocity_high'].sum()):,} rows."
                ),
            }
        )
    else:
        high_conf = pd.read_csv(UC_FILES["UC4"]["high_conf"])
        out.update(
            {
                "entity": "card/device spread",
                "unique_primary": fmt_num(df["cardTokenUc4"].nunique()),
                "primary_label": "unique UC4 card tokens",
                "secondary": fmt_num(df["deviceId"].nunique()),
                "secondary_label": "unique devices",
                "feature_sentence": (
                    f"Mean devices per card in 24 hours is "
                    f"{fmt_num(df['devices_per_card_24h'].mean())}; "
                    f"mean transactions per card in 24 hours is "
                    f"{fmt_num(df['txns_per_card_24h'].mean())}; "
                    f"median seconds since previous same-card event is "
                    f"{fmt_num(df['seconds_since_prev_card_event'].median())}."
                ),
                "rule_sentence": (
                    f"The expanded UC4 consolidated file has {len(df):,} rows. "
                    f"The stricter high-confidence UC4 file has {len(high_conf):,} rows."
                ),
            }
        )
    return out


def html_table(headers: list[str], rows: list[list[str]]) -> str:
    head = "".join(f"<th>{escape(h)}</th>" for h in headers)
    body_rows = []
    for row in rows:
        body_rows.append("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body_rows)}</tbody></table>"


def metric_summary_rows(df: pd.DataFrame, metrics: list[str]) -> list[list[str]]:
    rows: list[list[str]] = []
    for metric in metrics:
        if metric not in df.columns:
            continue
        clean = pd.to_numeric(df[metric], errors="coerce").dropna()
        if clean.empty:
            continue
        rows.append(
            [
                escape(metric),
                fmt_num(clean.mean()),
                fmt_num(clean.median()),
                fmt_num(clean.quantile(0.9)),
                fmt_num(clean.max()),
            ]
        )
    return rows


def top_entity_rows(df: pd.DataFrame, column: str, n: int = 8) -> list[list[str]]:
    counts = top_counts(df, column, n)
    total = len(df)
    return [
        [escape(str(idx)), fmt_num(count), pct(float(count), float(total))]
        for idx, count in counts.items()
    ]


def top_event_rows(df: pd.DataFrame, columns: list[str], n: int = 8) -> list[list[str]]:
    existing = [col for col in columns if col in df.columns]
    top = df.head(n)
    rows: list[list[str]] = []
    for _, row in top.iterrows():
        output = []
        for col in existing:
            value = row[col]
            if isinstance(value, float):
                output.append(escape(fmt_num(value)))
            else:
                output.append(escape(str(value)))
        rows.append(output)
    return rows


def img(path: str, caption: str) -> str:
    return (
        f'<figure><img src="../{escape(path)}" alt="{escape(caption)}" />'
        f"<figcaption>{escape(caption)}</figcaption></figure>"
    )


def main() -> None:
    DOCS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)

    results = load_results()
    populations = {uc: line_count(paths["matrix"]) for uc, paths in UC_FILES.items()}
    flagged = {uc: line_count(paths["flagged"]) for uc, paths in UC_FILES.items()}
    summaries = {
        uc: describe_use_case(uc, df, populations[uc], flagged[uc])
        for uc, df in results.items()
    }

    population_chart = save_bar(
        "population_to_final_rows.png",
        pd.Series({uc: len(df) for uc, df in results.items()}),
        "Final Consolidated Output Size",
        "Rows",
        COLORS["dark"],
    )
    flagged_chart = save_bar(
        "rule_flagged_population.png",
        pd.Series(flagged),
        "Rule-Flagged Candidate Population",
        "Rows",
        COLORS["mid"],
    )
    overlap_paths = {
        uc: save_bar(
            f"{uc.lower()}_overlap_distribution.png",
            df["overlap_count"].value_counts().sort_index(),
            f"{uc} Model Agreement Distribution",
            "Rows",
            COLORS[uc],
        )
        for uc, df in results.items()
    }
    funding_chart = save_bar(
        "funding_source_mix.png",
        pd.concat(
            [
                top_counts(df, "fundingSource", 5).rename(uc)
                for uc, df in results.items()
            ],
            axis=1,
        )
        .fillna(0)
        .sum(axis=1)
        .sort_values(ascending=False),
        "Funding Source Mix Across Final Outputs",
        "Rows",
        COLORS["accent"],
    )
    behavior_chart = save_grouped_metric_chart(results)
    uc1_feature_chart = save_bar(
        "uc1_feature_profile.png",
        pd.Series(
            {
                "cards/device 1h": results["UC1"]["cards_per_device_1h"].mean(),
                "cards/device 24h": results["UC1"]["cards_per_device_24h"].mean(),
                "new cards 24h": results["UC1"]["unique_new_cards_24h"].mean(),
                "rolling declines": results["UC1"]["rolling_decline_count"].mean(),
                "BIN diversity 7d": results["UC1"]["card_bin_diversity_7d"].mean(),
            }
        ),
        "UC1 Final Shortlist Feature Profile",
        "Mean value",
        COLORS["UC1"],
        horizontal=True,
    )
    uc3_feature_chart = save_bar(
        "uc3_feature_profile.png",
        pd.Series(
            {
                "ZIPs/device 10m": results["UC3"]["unique_zips_device_10m"].mean(),
                "ZIPs/device 1h": results["UC3"]["unique_zips_device_1h"].mean(),
                "failed txns 1h": results["UC3"]["failed_txns_device_1h"].mean(),
                "decline rate x10": results["UC3"]["decline_rate_24h"].mean() * 10,
                "new-card fail ratio x10": results["UC3"]["new_card_fail_ratio_24h"].mean() * 10,
            }
        ),
        "UC3 ZIP Velocity And Friction Profile",
        "Mean value; rates multiplied by 10",
        COLORS["UC3"],
        horizontal=True,
    )
    uc4_cards_chart = save_bar(
        "uc4_top_card_clusters.png",
        top_counts(results["UC4"], "cardTokenUc4", 10),
        "UC4 Largest Card Clusters In Expanded Consolidated Output",
        "Rows",
        COLORS["UC4"],
        horizontal=True,
    )
    uc4_time_chart = save_line_or_hist(
        "uc4_time_spacing_histogram.png",
        results["UC4"]["seconds_since_prev_card_event"].clip(upper=3600),
        "UC4 Same-Card Event Spacing, Clipped At One Hour",
        "Seconds since previous same-card event",
        COLORS["UC4"],
    )
    score_charts = {
        "UC1": save_line_or_hist(
            "uc1_candidate_score_histogram.png",
            results["UC1"]["candidate_score"],
            "UC1 Candidate Score Distribution",
            "Candidate score",
            COLORS["UC1"],
        ),
        "UC3": save_line_or_hist(
            "uc3_candidate_score_histogram.png",
            results["UC3"]["candidate_score"],
            "UC3 Candidate Score Distribution",
            "Candidate score",
            COLORS["UC3"],
        ),
        "UC4": save_line_or_hist(
            "uc4_candidate_score_histogram.png",
            results["UC4"]["candidate_score"],
            "UC4 Candidate Score Distribution",
            "Candidate score",
            COLORS["UC4"],
        ),
    }
    uc4_decline_by_funding = save_bar(
        "uc4_decline_rate_by_funding.png",
        results["UC4"]
        .groupby("fundingSource")["decline_rate_card_24h"]
        .mean()
        .sort_values(ascending=False),
        "UC4 Mean Decline Rate By Funding Source",
        "Mean decline_rate_card_24h",
        COLORS["accent"],
    )
    model_family_rows = []
    family_figs = []
    for uc, df in results.items():
        counts = model_family_counts(df)
        family_rows = pd.Series({k: counts.get(k, 0) for k in ["OOSPCA", "REPCA", "HBA", "ECOD"]})
        family_figs.append(
            save_bar(
                f"{uc.lower()}_model_family_contribution.png",
                family_rows,
                f"{uc} Model Family Occurrences In Final Output",
                "Occurrences in model_list",
                COLORS[uc],
            )
        )
        model_family_rows.append(
            [
                uc,
                fmt_num(family_rows["OOSPCA"]),
                fmt_num(family_rows["REPCA"]),
                fmt_num(family_rows["HBA"]),
                fmt_num(family_rows["ECOD"]),
            ]
        )

    comparison_rows = [
        [
            uc,
            summaries[uc]["population"],
            summaries[uc]["flagged"],
            summaries[uc]["final"],
            summaries[uc]["selection_rate"],
            summaries[uc]["overlap_mean"],
            summaries[uc]["overlap_max"],
        ]
        for uc in ["UC1", "UC3", "UC4"]
    ]

    entity_rows = [
        [
            uc,
            summaries[uc]["entity"],
            summaries[uc]["unique_primary"],
            summaries[uc]["primary_label"],
            summaries[uc]["secondary"],
            summaries[uc]["secondary_label"],
            escape(summaries[uc]["funding"]),
        ]
        for uc in ["UC1", "UC3", "UC4"]
    ]

    uc4 = results["UC4"]
    uc4_high = pd.read_csv(UC_FILES["UC4"]["high_conf"])
    uc4_cluster = (
        uc4.groupby("cardTokenUc4")
        .agg(
            rows=("purchaseId", "size"),
            mean_overlap=("overlap_count", "mean"),
            mean_amount=("totalValue", "mean"),
            mean_devices_24h=("devices_per_card_24h", "mean"),
            mean_decline=("decline_rate_card_24h", "mean"),
        )
        .sort_values(["rows", "mean_overlap"], ascending=False)
        .head(8)
        .reset_index()
    )
    uc4_cluster_rows = [
        [
            escape(str(row.cardTokenUc4)),
            fmt_num(row.rows),
            fmt_num(row.mean_overlap),
            fmt_num(row.mean_amount),
            fmt_num(row.mean_devices_24h),
            fmt_num(row.mean_decline, 4),
        ]
        for row in uc4_cluster.itertuples(index=False)
    ]
    score_metrics = [
        "candidate_score",
        "best_oscore",
        "best_rescore",
        "best_hbascore",
        "best_ecodscore",
    ]
    uc1_metric_rows = metric_summary_rows(
        results["UC1"],
        [
            "cards_per_device_1h",
            "cards_per_device_24h",
            "unique_new_cards_24h",
            "rolling_decline_count",
            "decline_rate_24h",
            "candidate_score",
        ],
    )
    uc3_metric_rows = metric_summary_rows(
        results["UC3"],
        [
            "unique_zips_device_10m",
            "unique_zips_device_1h",
            "failed_txns_device_1h",
            "decline_rate_24h",
            "seconds_since_prev_event",
            "candidate_score",
        ],
    )
    uc4_metric_rows = metric_summary_rows(
        results["UC4"],
        [
            "devices_per_card_24h",
            "txns_per_card_24h",
            "failed_txns_card_24h",
            "decline_rate_card_24h",
            "seconds_since_prev_card_event",
            "candidate_score",
        ],
    )
    score_summary_rows = []
    for uc in ["UC1", "UC3", "UC4"]:
        for row in metric_summary_rows(results[uc], score_metrics):
            score_summary_rows.append([uc, *row])

    report_title = "Consolidated Fraud Detection POC Report: UC1, UC3, and UC4"
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>{escape(report_title)}</title>
  <style>
    @page {{ margin: 0.7in; }}
    body {{
      color: #1f2933;
      font-family: Arial, Helvetica, sans-serif;
      font-size: 10.5pt;
      line-height: 1.45;
      margin: 34px;
    }}
    h1 {{
      color: #111827;
      font-size: 24pt;
      line-height: 1.15;
      margin: 0 0 8px 0;
    }}
    h2 {{
      border-bottom: 2px solid #d9e2ec;
      color: #102a43;
      font-size: 16pt;
      margin: 26px 0 10px 0;
      padding-bottom: 4px;
    }}
    h3 {{
      color: #243b53;
      font-size: 12.5pt;
      margin: 18px 0 7px 0;
    }}
    p {{ margin: 8px 0; text-align: justify; }}
    ul {{ margin: 6px 0 10px 22px; }}
    li {{ margin: 3px 0; }}
    .cover {{
      border-bottom: 4px solid #102a43;
      margin-bottom: 18px;
      padding-bottom: 18px;
    }}
    .subtitle {{ color: #52606d; font-size: 12pt; margin-top: 6px; }}
    .meta {{ color: #52606d; font-size: 9.5pt; margin-top: 12px; }}
    .callout {{
      background: #f4f7fb;
      border-left: 5px solid #284b63;
      margin: 14px 0;
      padding: 10px 12px;
    }}
    .risk {{
      background: #fff7ed;
      border-left: 5px solid #b45f06;
      margin: 14px 0;
      padding: 10px 12px;
    }}
    table {{
      border-collapse: collapse;
      font-size: 9.5pt;
      margin: 10px 0 14px 0;
      width: 100%;
    }}
    th, td {{
      border: 1px solid #cbd5e1;
      padding: 6px 7px;
      vertical-align: top;
    }}
    th {{
      background: #eaf0f6;
      color: #102a43;
      text-align: left;
    }}
    figure {{ margin: 15px 0 18px 0; page-break-inside: avoid; }}
    img {{ max-width: 100%; width: 100%; }}
    figcaption {{ color: #52606d; font-size: 9pt; margin-top: 4px; }}
    code {{
      background: #f2f4f7;
      border-radius: 3px;
      font-family: Consolas, Monaco, monospace;
      font-size: 9pt;
      padding: 1px 3px;
    }}
    .page-break {{ page-break-before: always; }}
  </style>
</head>
<body>
  <div class="cover">
    <h1>{escape(report_title)}</h1>
    <div class="subtitle">Event-level anomaly detection results, model agreement, statistical evidence, and delivery alignment.</div>
    <div class="meta">Generated from local project artifacts on 2026-04-26. Primary sources: UC1, UC3, and UC4 result CSVs under <code>results/</code>.</div>
  </div>

  <h2>Executive Summary</h2>
  <p>
    This document consolidates the UC1, UC3, and UC4 POC outputs into one review-ready report.
    The report is intentionally direct: these outputs are suspicious-event packages, not supervised
    fraud determinations. The models do not prove fraud, and the results should not be presented as
    chargeback-confirmed truth. What they do provide is a ranked, explainable set of events where
    rule logic, engineered behavior, and unsupervised model agreement point to abnormal activity.
  </p>
  <p>
    UC1 is the cleanest model-agreement package. UC3 is the most selective package. UC4 is the
    broadest and most operationally clustered package, especially when the expanded 3,610-row
    consolidated output is used. The best use of these outputs is analyst triage: start with overlap,
    then review entity concentration, then inspect the behavioral features behind the row.
  </p>
  <div class="callout">
    <strong>Bottom line:</strong> UC1 and UC3 show very tight ensemble agreement on small shortlists.
    UC4 shows a larger and more diverse suspicious population, with the strongest rows concentrated
    around recurring card/device clusters. None of the three should be sold as a black-box fraud labeler.
  </div>

  {html_table(
      ["Use Case", "Full Event Matrix", "Rule-Flagged Candidates", "Final Rows", "Final Selection Rate", "Mean Overlap", "Max Overlap"],
      comparison_rows,
  )}
  {img(population_chart, "Final consolidated row counts by use case.")}
  {img(flagged_chart, "Rule-flagged candidate population used to anchor or focus the anomaly workflow.")}

  <h2>POC Delivery Alignment</h2>
  <p>
    The report follows the practical requirements reflected in the POC materials and implementation:
    event-level outputs, clear entity context, Pattern or rule alignment, multiple anomaly families,
    model agreement rather than single-score dependence, and a reviewable final artifact. The work also
    keeps the important caveat visible: unsupervised anomaly ranking is a triage mechanism. It needs
    analyst review, case linkage, and downstream validation before operational action.
  </p>
  <ul>
    <li><strong>Event-level reviewability:</strong> final rows retain purchase, device, account, merchant, time, amount, and funding-source context.</li>
    <li><strong>Behavioral features:</strong> features are causal rolling-window indicators rather than post-hoc labels.</li>
    <li><strong>Rule alignment:</strong> UC1 uses cards-per-device Pattern anchors; UC3 uses ZIP-velocity LOW/HIGH anchors; UC4 uses card/device spread and physical-card behavior.</li>
    <li><strong>Ensemble approach:</strong> OOSPCA, REPCA, HBA, and ECOD are used to reduce dependence on one detector family.</li>
    <li><strong>Deliverable shape:</strong> the final outputs are compact enough to review and include the backing CSV, JSON, build summary, and per-model exports where available.</li>
  </ul>

  <h2>Methodology</h2>
  <p>
    Each use case follows the same broad delivery pattern. First, a causal event-level matrix is built
    from the source transactions. Second, rule or Pattern indicators are calculated so the model output
    can be compared against a business-readable suspicious behavior definition. Third, multiple SML
    anomaly models are trained or retained across four families: OOSPCA, REPCA, HBA, and ECOD. Fourth,
    candidate events are scored and consolidated by event identity. The final ranking gives priority to
    overlap count, then average model rank, and then use-case-specific support fields.
  </p>
  <p>
    The report does not normalize all raw model scores into one artificial universal score. That would
    make the output look cleaner than it really is. OOSPCA, REPCA, HBA, and ECOD expose different score
    distributions and should be interpreted within family. The combined ranking is therefore based on
    agreement and rank stability rather than pretending that every score is measured on the same scale.
  </p>

  <h2>Cross-Use-Case Comparison</h2>
  <p>
    The three use cases are not interchangeable. UC1 is about devices accumulating card credentials.
    UC3 is about a device moving across ZIP codes too quickly. UC4 is about card-level spread across
    devices, accounts, ZIPs, and physical-card identities. Comparing raw score values across use cases
    would be misleading because each model family exposes a different score scale. The safer comparison
    is final selection rate, overlap count, entity concentration, and the feature profile of the final rows.
  </p>
  {html_table(
      ["Use Case", "Primary Pattern", "Primary Count", "Primary Entity", "Secondary Count", "Secondary Entity", "Funding Mix"],
      entity_rows,
  )}
  {img(behavior_chart, "Selected behavioral intensity indicators from final outputs.")}
  {img(funding_chart, "Funding-source composition across the final consolidated outputs.")}

  <h2>Model Agreement</h2>
  <p>
    Model agreement is the most important ranking signal in these reports. A row that appears across
    several model families is more credible than a row that is extreme under only one scoring method.
    UC1 and UC3 have very high agreement. UC4 has a wider agreement distribution, which is expected
    because the expanded UC4 output is intentionally broader than the stricter 250-row high-confidence file.
  </p>
  {html_table(["Use Case", "OOSPCA", "REPCA", "HBA", "ECOD"], model_family_rows)}
  {html_table(["Use Case", "Score Field", "Mean", "Median", "P90", "Max"], score_summary_rows)}
  {img(overlap_paths["UC1"], "UC1 final rows are concentrated at very high overlap.")}
  {img(overlap_paths["UC3"], "UC3 final rows show unanimous 12-model agreement.")}
  {img(overlap_paths["UC4"], "UC4 expanded output has a wider agreement spread than UC1 or UC3.")}
  {''.join(img(path, "Model family occurrence chart.") for path in family_figs)}

  <div class="page-break"></div>
  <h2>UC1 Detailed Findings</h2>
  <p>
    UC1 targets devices that accumulate or use too many cards in short time windows. The final UC1
    consolidated file contains {summaries["UC1"]["final"]} suspicious events selected from a full matrix
    of {summaries["UC1"]["population"]} rows. The selection rate is {summaries["UC1"]["selection_rate"]}.
    The final output is small, concentrated, and strongly supported by the ensemble.
  </p>
  <p>
    {escape(summaries["UC1"]["rule_sentence"])} {escape(summaries["UC1"]["feature_sentence"])}
    The result is consistent with the UC1 target: concentrated card introduction and heavy payment
    friction around a limited set of devices.
  </p>
  <p>
    The strongest UC1 point is agreement. The mean overlap is {summaries["UC1"]["overlap_mean"]}, the
    median overlap is {summaries["UC1"]["overlap_median"]}, and the maximum overlap is
    {summaries["UC1"]["overlap_max"]}. This makes the final 100-row UC1 file a defensible analyst
    shortlist. It does not make it a confirmed fraud list.
  </p>
  {img(uc1_feature_chart, "UC1 feature profile for the final 100 suspicious events.")}
  {img(score_charts["UC1"], "UC1 candidate score distribution for the consolidated output.")}
  {html_table(["Metric", "Mean", "Median", "P90", "Max"], uc1_metric_rows)}
  <h3>UC1 Entity Concentration</h3>
  <p>
    UC1 should be reviewed primarily by device. The following table shows the largest device
    concentrations in the final output. A device appearing several times in the final event package is
    more operationally useful than a one-row mathematical outlier because it suggests repeat behavior.
  </p>
  {html_table(["Device ID", "Rows", "Share Of UC1 Final"], top_entity_rows(results["UC1"], "deviceId"))}
  <h3>UC1 Front-Of-File Examples</h3>
  {html_table(
      ["purchaseId", "deviceId", "utcTime", "fundingSource", "totalValue", "overlap_count", "candidate_score"],
      top_event_rows(results["UC1"], ["purchaseId", "deviceId", "utcTime", "fundingSource", "totalValue", "overlap_count", "candidate_score"], 8),
  )}
  <div class="risk">
    <strong>UC1 limitation:</strong> the final package is intentionally rule-anchored. That improves
    explainability, but it can underrepresent abnormal behavior outside the cards-per-device pattern.
    The REPCA full-population export partly addresses this, but operational validation is still needed.
  </div>

  <h2>UC3 Detailed Findings</h2>
  <p>
    UC3 targets rapid ZIP-code movement by the same device. It is the most selective of the three
    packages. Only {summaries["UC3"]["flagged"]} rows met the UC3 rule-flag conditions out of
    {summaries["UC3"]["population"]} source rows, and all {summaries["UC3"]["final"]} final rows were
    retained in the consolidated result. The final selection rate is {summaries["UC3"]["selection_rate"]}.
  </p>
  <p>
    {escape(summaries["UC3"]["rule_sentence"])} {escape(summaries["UC3"]["feature_sentence"])}
    This is a severe behavioral profile: rapid geographic movement, repeated failures, and compressed
    event timing. The package is small enough for direct manual review.
  </p>
  <p>
    The most important UC3 result is unanimous agreement. Every final UC3 event appears across all 12
    retained models. That is a strong stability signal for an unsupervised workflow, especially because
    the 12 models span PCA-style, robust PCA-style, histogram-based, and empirical-distribution methods.
  </p>
  {img(uc3_feature_chart, "UC3 ZIP velocity and payment-friction profile for final events.")}
  {img(score_charts["UC3"], "UC3 candidate score distribution for the consolidated output.")}
  {html_table(["Metric", "Mean", "Median", "P90", "Max"], uc3_metric_rows)}
  <h3>UC3 Entity Concentration</h3>
  <p>
    UC3 is device-led, but ZIP-code spread is the behavior that makes the device suspicious. Repeat
    devices should be reviewed with their ZIP sequence, failure pattern, and event spacing rather than
    as isolated rows.
  </p>
  {html_table(["Device ID", "Rows", "Share Of UC3 Final"], top_entity_rows(results["UC3"], "deviceId"))}
  {html_table(["ZIP Code", "Rows", "Share Of UC3 Final"], top_entity_rows(results["UC3"], "zipCode"))}
  <h3>UC3 Front-Of-File Examples</h3>
  {html_table(
      ["purchaseId", "deviceId", "utcTime", "zipCode", "fundingSource", "overlap_count", "candidate_score"],
      top_event_rows(results["UC3"], ["purchaseId", "deviceId", "utcTime", "zipCode", "fundingSource", "overlap_count", "candidate_score"], 8),
  )}
  <div class="risk">
    <strong>UC3 limitation:</strong> the shortlist is extremely narrow. That is useful for a POC review,
    but it also means recall is not established. UC3 may miss slower or lower-velocity geographic abuse.
  </div>

  <h2>UC4 Detailed Findings</h2>
  <p>
    UC4 targets card-level spread across devices, accounts, ZIPs, and physical-card identifiers. The
    active expanded output, <code>{escape(rel(UC_FILES["UC4"]["results"]))}</code>, contains
    {summaries["UC4"]["final"]} rows. The stricter high-confidence UC4 file contains
    {len(uc4_high):,} rows. Both are useful, but they answer different questions: the 250-row file is
    better for immediate analyst review, while the 3,610-row file is better for coverage and cluster
    analysis.
  </p>
  <p>
    {escape(summaries["UC4"]["feature_sentence"])} UC4 has {summaries["UC4"]["unique_primary"]}
    unique UC4 card tokens and {summaries["UC4"]["secondary"]} unique devices in the expanded output.
    The broader size is not a defect by itself. It reflects that UC4 is capturing several sub-patterns,
    not one narrow signature.
  </p>
  <p>
    The high-confidence UC4 subset previously showed a very strong front-of-file card cluster pattern.
    The expanded output preserves that operational story while adding weaker, lower-overlap rows. For
    review work, analysts should sort by overlap count and card token first, then inspect device spread,
    physical-card spread, funding source, and recent failure behavior.
  </p>
  {img(uc4_cards_chart, "Largest UC4 card clusters in the expanded 3,610-row consolidated output.")}
  {img(uc4_time_chart, "UC4 same-card event spacing distribution, clipped at one hour for readability.")}
  {img(score_charts["UC4"], "UC4 candidate score distribution for the expanded consolidated output.")}
  {img(uc4_decline_by_funding, "UC4 mean decline rate by funding source in the expanded output.")}
  {html_table(["Metric", "Mean", "Median", "P90", "Max"], uc4_metric_rows)}
  {html_table(
      ["Card Token", "Rows", "Mean Overlap", "Mean Amount", "Mean Devices 24h", "Mean Decline Rate"],
      uc4_cluster_rows,
  )}
  <h3>UC4 Entity Concentration</h3>
  {html_table(["UC4 Card Token", "Rows", "Share Of UC4 Expanded"], top_entity_rows(results["UC4"], "cardTokenUc4"))}
  {html_table(["Physical Card Token", "Rows", "Share Of UC4 Expanded"], top_entity_rows(results["UC4"], "physicalCardToken"))}
  <h3>UC4 Front-Of-File Examples</h3>
  {html_table(
      ["purchaseId", "cardTokenUc4", "physicalCardToken", "zipCode", "fundingSource", "overlap_count", "candidate_score"],
      top_event_rows(results["UC4"], ["purchaseId", "cardTokenUc4", "physicalCardToken", "zipCode", "fundingSource", "overlap_count", "candidate_score"], 8),
  )}
  <div class="risk">
    <strong>UC4 limitation:</strong> the expanded output is not uniformly high confidence. Some rows have
    much weaker model agreement than the 250-row file. UC4 should be reviewed as a cluster investigation
    queue, not as 3,610 equally severe events.
  </div>

  <h2>Operational Review Guidance</h2>
  <p>
    The recommended workflow is simple and defensible. First, sort each use case by model overlap and
    average rank. Second, group by the primary entity: device for UC1 and UC3, card token and physical
    card token for UC4. Third, review the rolling-window features instead of relying on raw score values.
    Fourth, connect events back to account, merchant, and payment outcomes before making decisions.
  </p>
  <ul>
    <li>UC1 triage key: deviceId, cards per device, new-card windows, decline rate, Pattern LOW/HIGH.</li>
    <li>UC3 triage key: deviceId, ZIP diversity in 10 minutes, failed transactions, decline rate, seconds since prior event.</li>
    <li>UC4 triage key: cardTokenUc4, physicalCardToken, devices per card, same-physical-card multi-ZIP behavior, funding source, overlap.</li>
  </ul>

  <h2>Quality Controls And Traceability</h2>
  <p>
    The strongest control in the current package is reproducibility from local artifacts. The report is
    generated from the CSV outputs rather than hand-entered summary numbers. The second control is the
    separation between rule flags, model scores, and final ranking. Keeping those fields separate makes
    it easier to audit why a row appears in the report and prevents the narrative from hiding weak spots.
  </p>
  <p>
    The weakest control is the lack of confirmed fraud labels in this workspace. Without labels, the POC
    cannot produce a measured precision or recall statement. That is not a reporting issue; it is a data
    limitation. The right next validation step is to sample reviewed events by overlap band and entity
    cluster, then compare analyst disposition or chargeback outcomes back to the current rankings.
  </p>

  <h2>What Not To Overclaim</h2>
  <p>
    These reports should not claim measured fraud precision, recall, AUC, or financial loss prevention
    unless confirmed labels are added later. The POC shows that the feature engineering and SML model
    suite can produce coherent suspicious-event queues. It does not establish that every row is fraudulent
    or that unlisted rows are safe.
  </p>
  <ul>
    <li>Do not compare raw OOSPCA, REPCA, HBA, and ECOD scores directly across families.</li>
    <li>Do not treat Pattern LOW/HIGH flags as ground-truth fraud labels.</li>
    <li>Do not treat UC4 expanded rows as equal in severity to UC4 high-confidence rows.</li>
    <li>Do not use these outputs for automated blocking without additional policy and validation controls.</li>
  </ul>

  <h2>Source Artifacts</h2>
  <p>
    Main files used for this consolidated report:
  </p>
  <ul>
    <li><code>{escape(rel(UC_FILES["UC1"]["results"]))}</code></li>
    <li><code>{escape(rel(UC_FILES["UC3"]["results"]))}</code></li>
    <li><code>{escape(rel(UC_FILES["UC4"]["results"]))}</code></li>
    <li><code>{escape(rel(UC_FILES["UC4"]["high_conf"]))}</code></li>
    <li><code>{escape(rel(UC_FILES["UC1"]["flagged"]))}</code></li>
    <li><code>{escape(rel(UC_FILES["UC3"]["flagged"]))}</code></li>
    <li><code>{escape(rel(UC_FILES["UC4"]["flagged"]))}</code></li>
  </ul>
</body>
</html>
"""

    html_path = DOCS / "consolidated_uc1_uc3_uc4_report.html"
    doc_path = DOCS / "consolidated_uc1_uc3_uc4_report.doc"
    html_path.write_text(html, encoding="utf-8")
    doc_path.write_text(html, encoding="utf-8")
    print(f"Wrote {rel(html_path)}")
    print(f"Wrote {rel(doc_path)}")
    print(f"Wrote assets in {rel(ASSETS)}")


if __name__ == "__main__":
    main()
