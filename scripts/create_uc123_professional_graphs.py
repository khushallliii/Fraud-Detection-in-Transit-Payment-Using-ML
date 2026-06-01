from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".mpl-cache"))

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


OUT = ROOT / "results" / "uc123_professional_graph_pack"

COLORS = {
    "ink": "#17212B",
    "muted": "#627083",
    "grid": "#DDE5EE",
    "bg": "#F7F9FC",
    "company": "#3B5BDB",
    "poc": "#029E73",
    "accent": "#D9480F",
    "gold": "#F08C00",
    "teal": "#0B7285",
    "violet": "#7048E8",
    "rose": "#C2255C",
    "slate": "#495057",
}


def finish(fig: plt.Figure, filename: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / filename, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def style(ax, title: str, subtitle: str | None = None, grid_axis: str = "y") -> None:
    ax.set_title(title, loc="left", fontsize=15, fontweight="bold", color=COLORS["ink"], pad=14)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=9.5, color=COLORS["muted"])
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#C7D0DA")
    ax.spines["bottom"].set_color("#C7D0DA")
    ax.tick_params(colors=COLORS["ink"], labelsize=9)
    if grid_axis:
        ax.grid(axis=grid_axis, color=COLORS["grid"], linewidth=0.8)
        ax.set_axisbelow(True)


def label_bars(ax, fmt="{:,.0f}", fontsize=8) -> None:
    for container in ax.containers:
        ax.bar_label(container, fmt=fmt, padding=3, fontsize=fontsize, color=COLORS["ink"])


def load(path: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / path)


def month_from_ms(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, unit="ms", errors="coerce").dt.to_period("M").astype(str)


def month_from_text(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, errors="coerce").dt.to_period("M").astype(str)


def normalize(s: pd.Series) -> pd.Series:
    s = pd.to_numeric(s, errors="coerce")
    lo, hi = s.min(), s.max()
    if pd.isna(lo) or pd.isna(hi) or hi == lo:
        return pd.Series(np.zeros(len(s)), index=s.index)
    return (s - lo) / (hi - lo)


def corr_matrix(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    return df[cols].apply(pd.to_numeric, errors="coerce").corr().fillna(0)


def draw_heatmap(ax, matrix: pd.DataFrame, title: str, subtitle: str | None = None, cmap="RdYlGn") -> None:
    im = ax.imshow(matrix.values, cmap=cmap, vmin=-1, vmax=1)
    ax.set_xticks(np.arange(matrix.shape[1]), matrix.columns, rotation=45, ha="right")
    ax.set_yticks(np.arange(matrix.shape[0]), matrix.index)
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            value = matrix.iloc[i, j]
            ax.text(j, i, f"{value:.2f}", ha="center", va="center", fontsize=8, color=COLORS["ink"])
    ax.set_title(title, loc="left", fontsize=15, fontweight="bold", color=COLORS["ink"], pad=14)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=9.5, color=COLORS["muted"])
    return im


@lru_cache(maxsize=1)
def uc2_event_counts() -> pd.Series:
    counts = pd.Series(dtype="int64")
    for chunk in pd.read_csv(ROOT / "data/processed/uc2_project_ready.csv", usecols=["eventType"], chunksize=1_000_000):
        counts = counts.add(chunk["eventType"].value_counts(), fill_value=0)
    return counts.astype(int)


def chart_01_executive_command_center() -> None:
    uc1 = load("results/uc1_event_based/uc1_event_consolidated_results.csv")
    uc3 = load("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    uc2m = load("data/pattern-detected-events/uc2_riic_medium.csv")
    uc2h = load("data/pattern-detected-events/uc2_riic_high.csv")
    cross = load("results/all_uc_flagged_devices_crosswalk.csv")
    counts = uc2_event_counts()

    fig = plt.figure(figsize=(15, 8))
    gs = fig.add_gridspec(2, 4, height_ratios=[0.85, 1.35], hspace=0.45, wspace=0.3)
    metrics = [
        ("UC1 final events", len(uc1), "10-model shortlist"),
        ("UC2 ready events", int(counts.sum()), "activation + handheld scan stream"),
        ("UC3 final events", len(uc3), "12-model shortlist"),
        ("Cross-UC devices", int((cross["uc_count"] >= 2).sum()), "multi-use-case overlap"),
    ]
    for i, (label, value, note) in enumerate(metrics):
        ax = fig.add_subplot(gs[0, i])
        ax.set_facecolor(COLORS["bg"])
        ax.text(0.04, 0.68, f"{value:,.0f}", fontsize=26, fontweight="bold", color=COLORS["ink"], transform=ax.transAxes)
        ax.text(0.04, 0.42, label, fontsize=11, fontweight="bold", color=COLORS["slate"], transform=ax.transAxes)
        ax.text(0.04, 0.2, note, fontsize=9, color=COLORS["muted"], transform=ax.transAxes)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_edgecolor("#D8E0EA")

    ax = fig.add_subplot(gs[1, :2])
    labels = ["UC1 Pattern\nLOW/HIGH anchors", "UC1 final\nshortlist", "UC2 MED/HIGH\nwindows", "UC3 final\nshortlist"]
    values = [
        int(uc1["pattern_cards_per_device_low"].sum() + uc1["pattern_cards_per_device_high"].sum()),
        len(uc1),
        len(uc2m) + len(uc2h),
        len(uc3),
    ]
    ax.bar(labels, values, color=[COLORS["company"], COLORS["poc"], COLORS["gold"], COLORS["teal"]])
    ax.set_yscale("log")
    ax.set_ylabel("Count, log scale")
    style(ax, "Operational Evidence Volume", "A compact view of Pattern anchors, model outputs, and UC2 rule windows.")
    label_bars(ax)

    ax = fig.add_subplot(gs[1, 2:])
    model_labels = ["UC1 models", "UC3 models"]
    ax.bar(model_labels, [10, 12], color=[COLORS["poc"], COLORS["teal"]])
    ax.set_ylim(0, 14)
    ax.set_ylabel("Live anomaly models")
    style(ax, "Model Ensemble Depth", "The POC uses multiple model families rather than single-score outputs.")
    label_bars(ax)

    fig.suptitle("UC1-UC3 Professional Fraud Detection Command Center", x=0.02, ha="left", fontsize=20, fontweight="bold", color=COLORS["ink"])
    finish(fig, "01_executive_command_center.png")


def chart_02_baseline_gap_matrix() -> None:
    rows = ["Short-window rule", "Longitudinal window", "Velocity signal", "Payment failure signal", "Model ensemble", "Review shortlist"]
    data = pd.DataFrame(
        {
            "Company Pattern": [1, 0, 0.5, 0.5, 0, 0],
            "POC UC1": [1, 1, 0.5, 1, 1, 1],
            "POC UC2": [1, 0.5, 0.5, 0, 0, 0.5],
            "POC UC3": [1, 1, 1, 1, 1, 1],
        },
        index=rows,
    )
    fig, ax = plt.subplots(figsize=(10, 6))
    im = ax.imshow(data.values, cmap="YlGnBu", vmin=0, vmax=1)
    ax.set_xticks(np.arange(data.shape[1]), data.columns)
    ax.set_yticks(np.arange(data.shape[0]), data.index)
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            label = "Full" if data.iloc[i, j] == 1 else "Partial" if data.iloc[i, j] == 0.5 else "Gap"
            ax.text(j, i, label, ha="center", va="center", fontsize=9, color=COLORS["ink"], fontweight="bold")
    ax.set_title("Capability Gap Matrix", loc="left", fontsize=16, fontweight="bold", color=COLORS["ink"], pad=14)
    ax.text(0, 1.03, "Shows where the POC extends static Pattern rules into broader operational capabilities.", transform=ax.transAxes, fontsize=9.5, color=COLORS["muted"])
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03)
    finish(fig, "02_capability_gap_matrix.png")


def chart_03_uc1_risk_radar() -> None:
    uc1 = load("results/uc1_event_based/uc1_event_consolidated_results.csv")
    features = [
        ("1h cards", "cards_per_device_1h", 3),
        ("24h cards", "cards_per_device_24h", 4),
        ("30d cards", "cards_per_device_30d", 4),
        ("Decline rate", "decline_rate_24h", 1),
        ("Card add rate", "card_add_rate", 1),
        ("BIN diversity", "card_bin_diversity_7d", 7),
    ]
    values = [min(uc1[col].mean() / baseline, 1.4) for _, col, baseline in features]
    baseline = [1] * len(features)
    angles = np.linspace(0, 2 * np.pi, len(features), endpoint=False).tolist()
    values += values[:1]
    baseline += baseline[:1]
    angles += angles[:1]
    fig, ax = plt.subplots(figsize=(7, 7), subplot_kw={"projection": "polar"})
    ax.plot(angles, baseline, color=COLORS["company"], linewidth=2, label="Company anchor")
    ax.fill(angles, baseline, color=COLORS["company"], alpha=0.08)
    ax.plot(angles, values, color=COLORS["poc"], linewidth=2.5, label="UC1 final mean")
    ax.fill(angles, values, color=COLORS["poc"], alpha=0.18)
    ax.set_xticks(angles[:-1], [name for name, _, _ in features])
    ax.set_yticks([0.5, 1.0, 1.4], ["0.5x", "1.0x", "1.4x"])
    ax.set_title("UC1 Risk Radar: Final Shortlist vs Rule Anchors", pad=22, fontsize=15, fontweight="bold", color=COLORS["ink"])
    ax.legend(loc="upper right", bbox_to_anchor=(1.28, 1.12), frameon=False)
    finish(fig, "03_uc1_risk_radar.png")


def chart_04_uc1_longitudinal_spaghetti() -> None:
    uc1 = load("results/uc1_event_based/uc1_event_consolidated_results.csv")
    windows = ["1h", "24h", "7d", "30d"]
    cols = ["cards_per_device_1h", "cards_per_device_24h", "cards_per_device_7d", "cards_per_device_30d"]
    fig, ax = plt.subplots(figsize=(10, 6))
    for _, row in uc1.iterrows():
        color = COLORS["accent"] if row["pattern_cards_per_device_high"] == 1 else COLORS["poc"]
        ax.plot(windows, [row[c] for c in cols], color=color, alpha=0.22, linewidth=1)
    ax.plot(windows, uc1[cols].mean(), color=COLORS["ink"], linewidth=3, marker="o", label="Final shortlist mean")
    ax.axhline(3, color=COLORS["company"], linestyle="--", linewidth=1.2, label="LOW threshold: 3")
    ax.axhline(4, color=COLORS["violet"], linestyle="--", linewidth=1.2, label="HIGH threshold: 4")
    ax.set_ylabel("Cards per device")
    style(ax, "UC1 Longitudinal Card Accumulation Paths", "Each line is a final shortlisted event; orange lines also hit Pattern HIGH.")
    ax.legend(frameon=False, loc="upper left")
    finish(fig, "04_uc1_longitudinal_spaghetti.png")


def chart_05_uc1_correlation_heatmap() -> None:
    uc1 = load("results/uc1_event_based/uc1_event_consolidated_results.csv")
    cols = ["cards_per_device_1h", "cards_per_device_24h", "cards_per_device_30d", "unique_new_cards_24h", "rolling_decline_count", "decline_rate_24h", "card_bin_diversity_7d", "card_add_rate"]
    fig, ax = plt.subplots(figsize=(10, 8))
    im = draw_heatmap(ax, corr_matrix(uc1, cols), "UC1 Feature Correlation Heatmap", "Identifies which suspicious behaviors move together in the final shortlist.")
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03)
    finish(fig, "05_uc1_feature_correlation_heatmap.png")


def chart_06_uc1_top_device_lollipop() -> None:
    devices = load("results/uc1_event_based/uc1_all_flagged_devices.csv").sort_values("flagged_event_count", ascending=False).head(15)
    labels = [v[:7] + "..." for v in devices["deviceId"]]
    y = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.hlines(y, 0, devices["flagged_event_count"], color="#B8C2CC", linewidth=2)
    ax.scatter(devices["flagged_event_count"], y, s=120, color=COLORS["poc"], edgecolor="white", linewidth=1.2)
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlabel("Flagged event count")
    style(ax, "UC1 Top Flagged Devices", "Lollipop ranking highlights concentrated device-level review candidates.")
    finish(fig, "06_uc1_top_device_lollipop.png")


def chart_07_uc1_value_risk_bubble() -> None:
    uc1 = load("results/uc1_event_based/uc1_event_consolidated_results.csv")
    fig, ax = plt.subplots(figsize=(10, 6))
    x = uc1["candidate_score"]
    y = uc1["totalValue"]
    size = 35 + normalize(uc1["failed_txns_device_24h"]) * 350
    color = uc1["decline_rate_24h"]
    sc = ax.scatter(x, y, s=size, c=color, cmap="YlOrRd", alpha=0.76, edgecolor="white", linewidth=0.8)
    ax.set_xlabel("Candidate score")
    ax.set_ylabel("Transaction value")
    style(ax, "UC1 Value-at-Risk Bubble Plot", "Bubble size = failed transactions in 24h; color = decline rate.")
    fig.colorbar(sc, ax=ax, label="Decline rate")
    finish(fig, "07_uc1_value_risk_bubble.png")


def chart_08_uc1_model_score_heatmap() -> None:
    uc1 = load("results/uc1_event_based/uc1_event_consolidated_results.csv").head(25).copy()
    score_cols = ["best_ecodscore", "best_hbascore", "best_rescore", "best_oscore"]
    matrix = uc1[score_cols].apply(normalize).fillna(0)
    matrix.index = [f"R{i+1}" for i in range(len(matrix))]
    matrix.columns = ["ECOD", "HBA", "REPCA", "OOSPCA"]
    fig, ax = plt.subplots(figsize=(8, 9))
    im = ax.imshow(matrix.values, cmap="viridis", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(np.arange(matrix.shape[1]), matrix.columns)
    ax.set_yticks(np.arange(matrix.shape[0]), matrix.index)
    ax.set_title("UC1 Top-25 Normalized Model-Family Score Heatmap", loc="left", fontsize=15, fontweight="bold", color=COLORS["ink"], pad=14)
    ax.text(0, 1.02, "Rows are final-ranked events; each score family is normalized independently.", transform=ax.transAxes, fontsize=9.5, color=COLORS["muted"])
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03)
    finish(fig, "08_uc1_model_score_heatmap.png")


def chart_09_uc1_month_funding_stacked() -> None:
    uc1 = load("results/uc1_event_based/uc1_event_consolidated_results.csv")
    uc1["month"] = month_from_ms(uc1["utcTime"])
    pivot = pd.crosstab(uc1["month"], uc1["fundingSource"].fillna("Missing"))
    fig, ax = plt.subplots(figsize=(11, 6))
    pivot.plot(kind="bar", stacked=True, ax=ax, color=[COLORS["poc"], COLORS["company"], COLORS["gold"], COLORS["rose"]][: len(pivot.columns)])
    ax.set_xlabel("Month")
    ax.set_ylabel("Shortlisted events")
    style(ax, "UC1 Monthly Shortlist by Funding Source", "Shows when suspicious new-card behavior concentrates over time.", grid_axis="y")
    ax.legend(frameon=False, title="Funding source")
    finish(fig, "09_uc1_month_funding_stacked.png")


def chart_10_uc2_density_hexbin() -> None:
    high = load("data/pattern-detected-events/uc2_riic_high.csv")
    fig, ax = plt.subplots(figsize=(10, 6))
    hb = ax.hexbin(high["window_duration_seconds"] / 60, high["infractions_in_window"], gridsize=42, cmap="magma", mincnt=1, bins="log")
    ax.axhline(3, color="white", linestyle="--", linewidth=1.2, label="Repeat threshold: 3")
    ax.set_xlabel("Window duration, minutes")
    ax.set_ylabel("Infractions in Pattern HIGH window")
    style(ax, "UC2 Infraction Density Hexbin", "Dense short-duration/high-infraction regions indicate stronger fare-evasion review candidates.")
    fig.colorbar(hb, ax=ax, label="log10(window count)")
    ax.legend(frameon=False)
    finish(fig, "10_uc2_density_hexbin.png")


def chart_11_uc2_lorenz_concentration() -> None:
    high = load("data/pattern-detected-events/uc2_riic_high.csv")
    account_totals = high.groupby("account_id")["infractions_in_window"].sum().sort_values()
    y = account_totals.cumsum() / account_totals.sum()
    x = np.arange(1, len(y) + 1) / len(y)
    fig, ax = plt.subplots(figsize=(8, 7))
    ax.plot(x, y, color=COLORS["accent"], linewidth=2.4, label="UC2 HIGH infractions")
    ax.plot([0, 1], [0, 1], color=COLORS["muted"], linestyle="--", label="Even distribution")
    ax.fill_between(x, y, x, color=COLORS["accent"], alpha=0.12)
    ax.set_xlabel("Cumulative share of accounts")
    ax.set_ylabel("Cumulative share of infractions")
    style(ax, "UC2 Account Concentration Curve", "Shows whether a small group of accounts drives a large share of repeat behavior.")
    ax.legend(frameon=False, loc="upper left")
    finish(fig, "11_uc2_lorenz_concentration.png")


def chart_12_uc2_monthly_area() -> None:
    med = load("data/pattern-detected-events/uc2_riic_medium.csv")
    high = load("data/pattern-detected-events/uc2_riic_high.csv")
    med_counts = med.assign(month=month_from_text(med["window_start"])).groupby("month").size()
    high_counts = high.assign(month=month_from_text(high["window_start"])).groupby("month").size()
    months = sorted(set(med_counts.index).union(high_counts.index))
    y1 = np.array([med_counts.get(m, 0) for m in months])
    y2 = np.array([high_counts.get(m, 0) for m in months])
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.stackplot(months, y1, y2, labels=["MEDIUM windows", "HIGH windows"], colors=[COLORS["company"], COLORS["accent"]], alpha=0.82)
    ax.set_ylabel("Pattern RIIC windows")
    ax.tick_params(axis="x", rotation=35)
    style(ax, "UC2 Monthly RIIC Window Area Chart", "Volume trend for inspector-triggered repeat behavior.")
    ax.legend(frameon=False, loc="upper left")
    finish(fig, "12_uc2_monthly_area.png")


def chart_13_uc2_severity_buckets() -> None:
    high = load("data/pattern-detected-events/uc2_riic_high.csv").copy()
    high["duration_bucket"] = pd.cut(high["window_duration_seconds"] / 60, bins=[0, 5, 30, 120, 1440, np.inf], labels=["0-5m", "5-30m", "30m-2h", "2h-24h", "24h+"])
    grouped = high.groupby("duration_bucket", observed=True)["infractions_in_window"].agg(["count", "mean", "max"])
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5), gridspec_kw={"width_ratios": [1.2, 1]})
    axes[0].bar(grouped.index.astype(str), grouped["count"], color=COLORS["accent"])
    axes[0].set_ylabel("HIGH windows")
    style(axes[0], "UC2 HIGH Windows by Duration Bucket", "Counts reveal where repeat behavior is concentrated.")
    label_bars(axes[0])
    axes[1].plot(grouped.index.astype(str), grouped["mean"], marker="o", color=COLORS["teal"], linewidth=2.4, label="Mean")
    axes[1].plot(grouped.index.astype(str), grouped["max"], marker="o", color=COLORS["gold"], linewidth=2.0, label="Max")
    axes[1].axhline(3, color=COLORS["muted"], linestyle="--", linewidth=1)
    axes[1].set_ylabel("Infractions")
    style(axes[1], "Infraction Severity by Duration", "Short windows with high counts are strong triage targets.")
    axes[1].legend(frameon=False)
    finish(fig, "13_uc2_severity_buckets.png")


def chart_14_uc2_top_account_profile() -> None:
    high = load("data/pattern-detected-events/uc2_riic_high.csv")
    grouped = high.groupby("account_id").agg(
        windows=("infractions_in_window", "size"),
        total_infractions=("infractions_in_window", "sum"),
        max_infractions=("infractions_in_window", "max"),
        mean_duration_min=("window_duration_seconds", lambda s: (s / 60).mean()),
    ).sort_values("total_infractions", ascending=False).head(15)
    matrix = grouped.apply(normalize).fillna(0)
    matrix.index = [idx[:7] + "..." for idx in matrix.index]
    fig, ax = plt.subplots(figsize=(9, 7))
    im = ax.imshow(matrix.values, cmap="YlOrRd", aspect="auto")
    ax.set_xticks(np.arange(matrix.shape[1]), ["Windows", "Total infractions", "Max infractions", "Mean duration"], rotation=35, ha="right")
    ax.set_yticks(np.arange(matrix.shape[0]), matrix.index)
    ax.set_title("UC2 Top Account Risk Profile Heatmap", loc="left", fontsize=15, fontweight="bold", color=COLORS["ink"], pad=14)
    ax.text(0, 1.02, "Top accounts ranked by total HIGH-window infractions; values normalized by metric.", transform=ax.transAxes, fontsize=9.5, color=COLORS["muted"])
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03)
    finish(fig, "14_uc2_top_account_profile_heatmap.png")


def chart_15_uc3_risk_radar() -> None:
    uc3 = load("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    features = [
        ("10m ZIPs", "unique_zips_device_10m", 6),
        ("1h ZIPs", "unique_zips_device_1h", 6),
        ("24h ZIPs", "unique_zips_device_24h", 6),
        ("1h failures", "failed_txns_device_1h", 6),
        ("Decline rate", "decline_rate_24h", 1),
        ("ZIP velocity", "zip_velocity_10m", 0.6),
    ]
    values = [min(uc3[col].mean() / baseline, 1.5) for _, col, baseline in features]
    baseline = [1] * len(features)
    angles = np.linspace(0, 2 * np.pi, len(features), endpoint=False).tolist()
    values += values[:1]
    baseline += baseline[:1]
    angles += angles[:1]
    fig, ax = plt.subplots(figsize=(7, 7), subplot_kw={"projection": "polar"})
    ax.plot(angles, baseline, color=COLORS["company"], linewidth=2, label="Pattern LOW anchor")
    ax.fill(angles, baseline, color=COLORS["company"], alpha=0.08)
    ax.plot(angles, values, color=COLORS["teal"], linewidth=2.5, label="UC3 final mean")
    ax.fill(angles, values, color=COLORS["teal"], alpha=0.18)
    ax.set_xticks(angles[:-1], [name for name, _, _ in features])
    ax.set_yticks([0.5, 1.0, 1.5], ["0.5x", "1.0x", "1.5x"])
    ax.set_title("UC3 Risk Radar: ZIP Velocity And Failure Profile", pad=22, fontsize=15, fontweight="bold", color=COLORS["ink"])
    ax.legend(loc="upper right", bbox_to_anchor=(1.32, 1.12), frameon=False)
    finish(fig, "15_uc3_risk_radar.png")


def chart_16_uc3_correlation_heatmap() -> None:
    uc3 = load("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    cols = ["unique_zips_device_10m", "unique_zips_device_1h", "unique_zips_device_24h", "failed_txns_device_1h", "decline_rate_24h", "zip_velocity_10m", "seconds_since_prev_zip_change", "new_card_fail_ratio_24h"]
    fig, ax = plt.subplots(figsize=(10, 8))
    im = draw_heatmap(ax, corr_matrix(uc3, cols), "UC3 Feature Correlation Heatmap", "Shows how ZIP velocity, failures, and timing interact in the final AVS shortlist.")
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03)
    finish(fig, "16_uc3_feature_correlation_heatmap.png")


def chart_17_uc3_velocity_failure_quadrants() -> None:
    uc3 = load("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    x = uc3["zip_velocity_10m"]
    y = uc3["failed_txns_device_1h"]
    x_med, y_med = x.median(), y.median()
    fig, ax = plt.subplots(figsize=(10, 6))
    colors = np.where(uc3["pattern_zip_velocity_high"] == 1, COLORS["accent"], COLORS["teal"])
    ax.scatter(x, y, s=100, c=colors, alpha=0.78, edgecolor="white", linewidth=0.8)
    ax.axvline(x_med, color=COLORS["muted"], linestyle="--", linewidth=1.2)
    ax.axhline(y_med, color=COLORS["muted"], linestyle="--", linewidth=1.2)
    ax.text(x_med * 1.01, y.max() * 0.96, "High velocity / high failure zone", color=COLORS["accent"], fontsize=10, fontweight="bold")
    ax.set_xlabel("ZIP velocity in 10 minutes")
    ax.set_ylabel("Failed transactions in 1 hour")
    style(ax, "UC3 Risk Quadrants: Velocity vs Failed Transactions", "Orange points also hit Pattern HIGH ZIP threshold.")
    finish(fig, "17_uc3_velocity_failure_quadrants.png")


def chart_18_uc3_timing_violin_like() -> None:
    uc3 = load("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    fig, ax = plt.subplots(figsize=(9, 6))
    data = np.log1p(uc3["seconds_since_prev_zip_change"].dropna())
    parts = ax.violinplot([data], showmeans=True, showmedians=True)
    for pc in parts["bodies"]:
        pc.set_facecolor(COLORS["teal"])
        pc.set_edgecolor(COLORS["ink"])
        pc.set_alpha(0.55)
    for key in ["cmeans", "cmedians", "cbars", "cmins", "cmaxes"]:
        parts[key].set_color(COLORS["ink"])
    ax.set_xticks([1], ["UC3 final shortlist"])
    ax.set_ylabel("log(1 + seconds since previous ZIP change)")
    style(ax, "UC3 ZIP Change Timing Distribution", "Log scale makes rapid and slow ZIP changes visible in one professional view.")
    finish(fig, "18_uc3_zip_timing_violin.png")


def chart_19_uc3_model_score_heatmap() -> None:
    uc3 = load("results/uc3_event_based/uc3_consolidated_sml_results.csv").head(25).copy()
    score_cols = ["best_ecodscore", "best_hbascore", "best_rescore", "best_oscore"]
    matrix = uc3[score_cols].apply(normalize).fillna(0)
    matrix.index = [f"R{i+1}" for i in range(len(matrix))]
    matrix.columns = ["ECOD", "HBA", "REPCA", "OOSPCA"]
    fig, ax = plt.subplots(figsize=(8, 9))
    im = ax.imshow(matrix.values, cmap="cividis", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(np.arange(matrix.shape[1]), matrix.columns)
    ax.set_yticks(np.arange(matrix.shape[0]), matrix.index)
    ax.set_title("UC3 Top-25 Normalized Model-Family Score Heatmap", loc="left", fontsize=15, fontweight="bold", color=COLORS["ink"], pad=14)
    ax.text(0, 1.02, "Rows are final-ranked events; each score family is normalized independently.", transform=ax.transAxes, fontsize=9.5, color=COLORS["muted"])
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03)
    finish(fig, "19_uc3_model_score_heatmap.png")


def chart_20_uc3_device_concentration() -> None:
    devices = load("results/uc3_event_based/uc3_all_flagged_devices.csv").sort_values("flagged_event_count", ascending=False).head(15)
    fig, ax = plt.subplots(figsize=(10, 7))
    labels = [v[:7] + "..." for v in devices["deviceId"]]
    y = np.arange(len(labels))
    ax.barh(y, devices["flagged_event_count"], color=COLORS["teal"])
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlabel("Flagged event count")
    style(ax, "UC3 Device Concentration Ranking", "High-count devices can become device-level monitoring or investigation targets.")
    for i, v in enumerate(devices["flagged_event_count"]):
        ax.text(v, i, f" {int(v)}", va="center", fontsize=9)
    finish(fig, "20_uc3_device_concentration.png")


def chart_21_cross_uc_overlap_network_matrix() -> None:
    combined = load("results/all_uc_flagged_devices_combined.csv")
    pivot = pd.crosstab(combined["deviceId"], combined["use_case"]).clip(upper=1)
    ucs = [c for c in ["UC1", "UC3", "UC4"] if c in pivot.columns]
    matrix = pd.DataFrame(0, index=ucs, columns=ucs, dtype=int)
    for a in ucs:
        for b in ucs:
            matrix.loc[a, b] = int(((pivot[a] == 1) & (pivot[b] == 1)).sum())
    fig, ax = plt.subplots(figsize=(8, 7))
    im = ax.imshow(matrix.values, cmap="PuBuGn")
    ax.set_xticks(np.arange(len(ucs)), ucs)
    ax.set_yticks(np.arange(len(ucs)), ucs)
    for i in range(len(ucs)):
        for j in range(len(ucs)):
            ax.text(j, i, f"{matrix.iloc[i, j]:,}", ha="center", va="center", fontweight="bold", color=COLORS["ink"], fontsize=12)
    ax.set_title("Cross-Use-Case Device Overlap Matrix", loc="left", fontsize=16, fontweight="bold", color=COLORS["ink"], pad=14)
    ax.text(0, 1.03, "Diagonal = total devices in each UC; off-diagonal = shared suspicious devices.", transform=ax.transAxes, fontsize=9.5, color=COLORS["muted"])
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03)
    finish(fig, "21_cross_uc_overlap_matrix.png")


def chart_22_cross_uc_triage_quadrant() -> None:
    combined = load("results/all_uc_flagged_devices_combined.csv")
    fig, ax = plt.subplots(figsize=(10, 6))
    colors = combined["use_case"].map({"UC1": COLORS["poc"], "UC3": COLORS["teal"], "UC4": COLORS["gold"]}).fillna(COLORS["muted"])
    x = combined["flagged_event_count"]
    y = combined["max_candidate_score"].fillna(0)
    size = 50 + normalize(combined["avg_overlap_count"].fillna(0)) * 260
    ax.scatter(x, y, s=size, c=colors, alpha=0.72, edgecolor="white", linewidth=0.8)
    ax.axvline(x.median(), color=COLORS["muted"], linestyle="--", linewidth=1.1)
    ax.axhline(y.median(), color=COLORS["muted"], linestyle="--", linewidth=1.1)
    ax.set_xlabel("Flagged event count by device")
    ax.set_ylabel("Max candidate score")
    style(ax, "Device Triage Quadrant Across UC1/UC3/UC4", "Top-right devices combine volume and severity; bubble size reflects model overlap.")
    handles = [plt.Line2D([0], [0], marker="o", color="w", label=k, markerfacecolor=v, markersize=9) for k, v in {"UC1": COLORS["poc"], "UC3": COLORS["teal"], "UC4": COLORS["gold"]}.items()]
    ax.legend(handles=handles, frameon=False, title="Use case")
    finish(fig, "22_cross_uc_device_triage_quadrant.png")


def main() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.titlesize": 14,
            "axes.labelsize": 10,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "figure.facecolor": "white",
        }
    )
    chart_01_executive_command_center()
    chart_02_baseline_gap_matrix()
    chart_03_uc1_risk_radar()
    chart_04_uc1_longitudinal_spaghetti()
    chart_05_uc1_correlation_heatmap()
    chart_06_uc1_top_device_lollipop()
    chart_07_uc1_value_risk_bubble()
    chart_08_uc1_model_score_heatmap()
    chart_09_uc1_month_funding_stacked()
    chart_10_uc2_density_hexbin()
    chart_11_uc2_lorenz_concentration()
    chart_12_uc2_monthly_area()
    chart_13_uc2_severity_buckets()
    chart_14_uc2_top_account_profile()
    chart_15_uc3_risk_radar()
    chart_16_uc3_correlation_heatmap()
    chart_17_uc3_velocity_failure_quadrants()
    chart_18_uc3_timing_violin_like()
    chart_19_uc3_model_score_heatmap()
    chart_20_uc3_device_concentration()
    chart_21_cross_uc_overlap_network_matrix()
    chart_22_cross_uc_triage_quadrant()
    print(f"Wrote professional graph pack to {OUT}")


if __name__ == "__main__":
    main()
