from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".mpl-cache"))

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


OUT = ROOT / "results" / "uc123_company_vs_poc_graphs"


COLORS = {
    "company": "#4C6FFF",
    "poc": "#00A676",
    "accent": "#E4572E",
    "muted": "#8A94A6",
    "dark": "#202A36",
    "gold": "#F2B134",
    "teal": "#2CB1BC",
    "rose": "#D95F76",
    "violet": "#7C5CFF",
    "gray_bg": "#F6F8FB",
}


def _finish(fig: plt.Figure, filename: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(OUT / filename, dpi=180, bbox_inches="tight")
    plt.close(fig)


def _bar_labels(ax, fmt="{:.0f}") -> None:
    for container in ax.containers:
        ax.bar_label(container, fmt=fmt, padding=3, fontsize=9)


def _style(ax, title: str, subtitle: str | None = None) -> None:
    ax.set_title(title, loc="left", fontsize=15, fontweight="bold", color=COLORS["dark"], pad=14)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=10, color="#536171")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#E6EAF0", linewidth=0.8)
    ax.set_axisbelow(True)


def _load_csv(path: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / path)


def _parse_month(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, errors="coerce").dt.to_period("M").astype(str)


def _donut(ax, values, labels, colors, title: str, subtitle: str | None = None) -> None:
    wedges, _ = ax.pie(
        values,
        colors=colors,
        startangle=90,
        wedgeprops={"width": 0.42, "edgecolor": "white", "linewidth": 2},
    )
    total = sum(values)
    legend_labels = [f"{label}: {value:,.0f} ({value / total:.0%})" for label, value in zip(labels, values)]
    ax.legend(wedges, legend_labels, frameon=False, loc="center left", bbox_to_anchor=(0.95, 0.5))
    ax.set_title(title, loc="left", fontsize=15, fontweight="bold", color=COLORS["dark"], pad=14)
    if subtitle:
        ax.text(-1.2, 1.05, subtitle, fontsize=10, color="#536171")


def _horizontal_bar(ax, labels, values, color, xlabel: str, title: str, subtitle: str | None = None) -> None:
    y = np.arange(len(labels))
    ax.barh(y, values, color=color)
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlabel(xlabel)
    _style(ax, title, subtitle)
    for i, value in enumerate(values):
        ax.text(value, i, f" {value:,.0f}", va="center", fontsize=9, color=COLORS["dark"])


@lru_cache(maxsize=1)
def _uc2_project_counts() -> pd.Series:
    counts = pd.Series(dtype="int64")
    for chunk in pd.read_csv(
        ROOT / "data/processed/uc2_project_ready.csv",
        usecols=["eventType"],
        chunksize=1_000_000,
    ):
        counts = counts.add(chunk["eventType"].value_counts(), fill_value=0)
    return counts.astype(int)


def chart_01_program_coverage() -> None:
    labels = ["UC1\nCards/device", "UC2\nInspector", "UC3\nAVS ZIPs"]
    company = [2, 2, 2]
    poc = [10, 1, 12]
    fig, ax = plt.subplots(figsize=(9, 5))
    x = range(len(labels))
    w = 0.34
    ax.bar([i - w / 2 for i in x], company, w, label="Company Pattern baseline", color=COLORS["company"])
    ax.bar([i + w / 2 for i in x], poc, w, label="POC delivered assets", color=COLORS["poc"])
    ax.set_xticks(list(x), labels)
    ax.set_ylabel("Count")
    ax.set_ylim(0, 14)
    _style(
        ax,
        "UC1-UC3 Coverage: Company Rules vs POC Assets",
        "Company counts Pattern rule thresholds/stages; POC counts live anomaly models for UC1/UC3 and UC2 project-ready dataset.",
    )
    _bar_labels(ax)
    ax.legend(frameon=False, loc="upper left")
    _finish(fig, "01_uc123_coverage_static_rules_vs_poc.png")


def chart_02_uc1_windows() -> None:
    labels = ["1h", "24h", "7d", "30d"]
    company = [3, 4, 0, 0]
    poc = [3, 4, 1, 1]
    fig, ax = plt.subplots(figsize=(9, 5))
    x = range(len(labels))
    w = 0.34
    ax.bar([i - w / 2 for i in x], company, w, label="Company threshold", color=COLORS["company"])
    ax.bar([i + w / 2 for i in x], poc, w, label="POC feature present", color=COLORS["poc"])
    ax.set_xticks(list(x), labels)
    ax.set_ylabel("Cards threshold / feature indicator")
    _style(
        ax,
        "UC1 Detection Horizon",
        "Company detects 1h and 24h bursts; POC adds 7d and 30d longitudinal accumulation.",
    )
    _bar_labels(ax)
    ax.legend(frameon=False, loc="upper right")
    _finish(fig, "02_uc1_detection_horizon_company_vs_poc.png")


def chart_03_uc1_result_volume() -> None:
    low = pd.read_csv(ROOT / "data/pattern-detected-events/uc1_cards_per_device_low.csv")
    high = pd.read_csv(ROOT / "data/pattern-detected-events/uc1_cards_per_device_high.csv")
    ruleflagged = pd.read_csv(ROOT / "results/uc1_event_based/uc1_event_feature_matrix_ruleflagged.csv")
    final = pd.read_csv(ROOT / "results/uc1_event_based/uc1_event_consolidated_results.csv")
    labels = ["Pattern LOW\nexport", "Pattern HIGH\nexport", "POC exact\nrule subset", "POC final\nensemble"]
    values = [len(low), len(high), len(ruleflagged), len(final)]
    colors = [COLORS["company"], COLORS["company"], COLORS["poc"], COLORS["poc"]]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(labels, values, color=colors)
    ax.set_ylabel("Events / windows")
    _style(ax, "UC1 Result Volume", "POC scored 832 Pattern-aligned events and distilled a 100-event review shortlist.")
    _bar_labels(ax)
    _finish(fig, "03_uc1_pattern_exports_vs_poc_shortlist.png")


def chart_04_uc1_model_agreement() -> None:
    df = pd.read_csv(ROOT / "results/uc1_event_based/uc1_event_consolidated_results.csv")
    counts = df["overlap_count"].value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar([str(i) for i in counts.index], counts.values, color=COLORS["poc"])
    ax.set_xlabel("Models agreeing on same event")
    ax.set_ylabel("Events in final 100")
    _style(ax, "UC1 Ensemble Agreement", "Final shortlist is dominated by 9-of-10 and 10-of-10 model consensus.")
    _bar_labels(ax)
    _finish(fig, "04_uc1_ensemble_overlap_distribution.png")


def chart_05_uc1_feature_lift() -> None:
    df = pd.read_csv(ROOT / "results/uc1_event_based/uc1_event_consolidated_results.csv")
    metrics = {
        "cards/device\n1h": (3, df["cards_per_device_1h"].mean()),
        "cards/device\n24h": (4, df["cards_per_device_24h"].mean()),
        "cards/device\n7d": (0, df["cards_per_device_7d"].mean()),
        "cards/device\n30d": (0, df["cards_per_device_30d"].mean()),
        "decline rate\n24h": (0, df["decline_rate_24h"].mean()),
    }
    labels = list(metrics)
    company = [v[0] for v in metrics.values()]
    poc = [v[1] for v in metrics.values()]
    fig, ax = plt.subplots(figsize=(10, 5))
    x = range(len(labels))
    w = 0.34
    ax.bar([i - w / 2 for i in x], company, w, label="Company rule threshold", color=COLORS["company"])
    ax.bar([i + w / 2 for i in x], poc, w, label="POC final-100 mean", color=COLORS["poc"])
    ax.set_xticks(list(x), labels)
    ax.set_ylabel("Feature value")
    _style(ax, "UC1 Final Shortlist Feature Profile", "POC keeps the rule anchors and adds longer-horizon/friction signals.")
    _bar_labels(ax, "{:.2f}")
    ax.legend(frameon=False, loc="upper left")
    _finish(fig, "05_uc1_final_shortlist_feature_profile.png")


def chart_06_uc2_data_readiness() -> None:
    counts = _uc2_project_counts()
    medium = pd.read_csv(ROOT / "data/pattern-detected-events/uc2_riic_medium.csv")
    high = pd.read_csv(ROOT / "data/pattern-detected-events/uc2_riic_high.csv")
    labels = ["Activations\nready", "Handheld scans\nready", "Pattern MED\nwindows", "Pattern HIGH\nwindows"]
    values = [
        int(counts.get("activation", 0)),
        int(counts.get("scan", 0)),
        len(medium),
        len(high),
    ]
    colors = [COLORS["poc"], COLORS["poc"], COLORS["company"], COLORS["company"]]
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(labels, values, color=colors)
    ax.set_yscale("log")
    ax.set_ylabel("Count, log scale")
    _style(ax, "UC2 Data Readiness vs Company Rule Outputs", "POC assembled activation and handheld scan streams needed for sequence modeling.")
    _bar_labels(ax)
    _finish(fig, "06_uc2_project_ready_events_vs_pattern_windows.png")


def chart_07_uc2_infraction_intensity() -> None:
    medium = pd.read_csv(ROOT / "data/pattern-detected-events/uc2_riic_medium.csv")
    high = pd.read_csv(ROOT / "data/pattern-detected-events/uc2_riic_high.csv")
    labels = ["MED\nmean", "MED\np95", "MED\nmax", "HIGH\nmean", "HIGH\np95", "HIGH\nmax"]
    values = [
        medium["infractions_in_window"].mean(),
        medium["infractions_in_window"].quantile(0.95),
        medium["infractions_in_window"].max(),
        high["infractions_in_window"].mean(),
        high["infractions_in_window"].quantile(0.95),
        high["infractions_in_window"].max(),
    ]
    colors = [COLORS["company"]] * 3 + [COLORS["accent"]] * 3
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(labels, values, color=colors)
    ax.axhline(3, color=COLORS["dark"], linestyle="--", linewidth=1.2, label="Company repeat threshold: 3")
    ax.set_ylabel("Infractions in window")
    _style(ax, "UC2 Repeat-Offender Intensity", "Pattern exports show many accounts far above the 3-infraction repeat threshold.")
    _bar_labels(ax, "{:.1f}")
    ax.legend(frameon=False, loc="upper left")
    _finish(fig, "07_uc2_riic_infraction_intensity.png")


def chart_08_uc3_windows() -> None:
    labels = ["10m", "1h", "12h", "24h", "7d"]
    company = [0, 0, 6, 0, 0]
    poc = [1, 1, 6, 1, 1]
    fig, ax = plt.subplots(figsize=(9, 5))
    x = range(len(labels))
    w = 0.34
    ax.bar([i - w / 2 for i in x], company, w, label="Company ZIP threshold", color=COLORS["company"])
    ax.bar([i + w / 2 for i in x], poc, w, label="POC feature present / threshold anchor", color=COLORS["poc"])
    ax.set_xticks(list(x), labels)
    ax.set_ylabel("Unique ZIP threshold / feature indicator")
    _style(ax, "UC3 Detection Horizon", "Company uses a 12h ZIP rule; POC adds velocity and cross-session windows.")
    _bar_labels(ax)
    ax.legend(frameon=False, loc="upper right")
    _finish(fig, "08_uc3_detection_horizon_company_vs_poc.png")


def chart_09_uc3_model_agreement() -> None:
    df = pd.read_csv(ROOT / "results/uc3_event_based/uc3_consolidated_sml_results.csv")
    counts = df["overlap_count"].value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar([str(i) for i in counts.index], counts.values, color=COLORS["poc"])
    ax.set_xlabel("Models agreeing on same event")
    ax.set_ylabel("Events in final UC3 shortlist")
    _style(ax, "UC3 Ensemble Agreement", "The 12-model suite concentrates on a compact AVS probing shortlist.")
    _bar_labels(ax)
    _finish(fig, "09_uc3_ensemble_overlap_distribution.png")


def chart_10_uc3_feature_profile() -> None:
    df = pd.read_csv(ROOT / "results/uc3_event_based/uc3_consolidated_sml_results.csv")
    metrics = {
        "unique ZIPs\n10m": (0, df["unique_zips_device_10m"].mean()),
        "unique ZIPs\n1h": (0, df["unique_zips_device_1h"].mean()),
        "unique ZIPs\n24h": (6, df["unique_zips_device_24h"].mean()),
        "failed txns\n1h": (0, df["failed_txns_device_1h"].mean()),
        "decline rate\n24h": (0, df["decline_rate_24h"].mean()),
    }
    labels = list(metrics)
    company = [v[0] for v in metrics.values()]
    poc = [v[1] for v in metrics.values()]
    fig, ax = plt.subplots(figsize=(10, 5))
    x = range(len(labels))
    w = 0.34
    ax.bar([i - w / 2 for i in x], company, w, label="Company rule threshold", color=COLORS["company"])
    ax.bar([i + w / 2 for i in x], poc, w, label="POC shortlist mean", color=COLORS["poc"])
    ax.set_xticks(list(x), labels)
    ax.set_ylabel("Feature value")
    _style(ax, "UC3 Final Shortlist Feature Profile", "POC captures short-window ZIP velocity plus payment failure behavior.")
    _bar_labels(ax, "{:.2f}")
    ax.legend(frameon=False, loc="upper left")
    _finish(fig, "10_uc3_final_shortlist_feature_profile.png")


def chart_11_cross_uc_devices() -> None:
    combined = pd.read_csv(ROOT / "results/all_uc_flagged_devices_combined.csv")
    cross = pd.read_csv(ROOT / "results/all_uc_flagged_devices_crosswalk.csv")
    uc_counts = combined[combined["use_case"].isin(["UC1", "UC3"])]["use_case"].value_counts()
    multi = int((cross["uc_count"] >= 2).sum())
    labels = ["UC1 flagged\ndevices", "UC3 flagged\ndevices", "2+ UC overlap\ndevices"]
    values = [int(uc_counts.get("UC1", 0)), int(uc_counts.get("UC3", 0)), multi]
    colors = [COLORS["poc"], COLORS["poc"], COLORS["gold"]]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(labels, values, color=colors)
    ax.set_ylabel("Devices")
    _style(ax, "Cross-Use-Case Device Signal", "Devices recurring across use cases are the highest-priority review candidates in the plan.")
    _bar_labels(ax)
    _finish(fig, "11_cross_uc_flagged_device_overlap.png")


def chart_12_uc1_ruleflagged_vs_final_distributions() -> None:
    rule = _load_csv("results/uc1_event_based/uc1_event_feature_matrix_ruleflagged.csv")
    final = _load_csv("results/uc1_event_based/uc1_event_consolidated_results.csv")
    columns = ["cards_per_device_1h", "cards_per_device_24h", "cards_per_device_7d", "cards_per_device_30d"]
    fig, axes = plt.subplots(1, 4, figsize=(14, 4.8), sharey=True)
    for ax, col in zip(axes, columns):
        ax.boxplot(
            [rule[col].dropna(), final[col].dropna()],
            tick_labels=["Rule\nsubset", "Final\nshortlist"],
            patch_artist=True,
            medianprops={"color": COLORS["dark"], "linewidth": 1.4},
            boxprops={"facecolor": "#DCE5FF", "edgecolor": COLORS["company"]},
            whiskerprops={"color": COLORS["muted"]},
            capprops={"color": COLORS["muted"]},
        )
        ax.collections
        ax.set_title(col.replace("_", "\n"), fontsize=10)
        ax.grid(axis="y", color="#E6EAF0")
        if col.endswith("1h"):
            ax.axhline(3, color=COLORS["accent"], linestyle="--", linewidth=1)
        if col.endswith("24h"):
            ax.axhline(4, color=COLORS["accent"], linestyle="--", linewidth=1)
    axes[0].set_ylabel("Unique cards per device")
    fig.suptitle("UC1 Distribution Shift: Pattern-Aligned Subset vs Final Ensemble Shortlist", x=0.01, ha="left", fontsize=15, fontweight="bold")
    fig.text(0.01, 0.92, "Boxplots show the final review list concentrates higher card accumulation, especially beyond Pattern's short windows.", color="#536171", fontsize=10)
    _finish(fig, "12_uc1_rule_subset_vs_final_boxplots.png")


def chart_13_uc1_funding_source_mix() -> None:
    final = _load_csv("results/uc1_event_based/uc1_event_consolidated_results.csv")
    counts = final["fundingSource"].fillna("Missing").value_counts()
    fig, ax = plt.subplots(figsize=(8, 5))
    _donut(
        ax,
        counts.values,
        counts.index,
        [COLORS["poc"], COLORS["company"], COLORS["gold"], COLORS["rose"]][: len(counts)],
        "UC1 Final Shortlist Funding Source Mix",
        "New funding sources dominate the suspicious-event review package.",
    )
    _finish(fig, "13_uc1_funding_source_donut.png")


def chart_14_uc1_pattern_anchor_mix() -> None:
    final = _load_csv("results/uc1_event_based/uc1_event_consolidated_results.csv")
    both = int(((final["pattern_cards_per_device_low"] == 1) & (final["pattern_cards_per_device_high"] == 1)).sum())
    low_only = int(((final["pattern_cards_per_device_low"] == 1) & (final["pattern_cards_per_device_high"] == 0)).sum())
    high_only = int(((final["pattern_cards_per_device_low"] == 0) & (final["pattern_cards_per_device_high"] == 1)).sum())
    neither = len(final) - both - low_only - high_only
    labels = ["LOW + HIGH", "LOW only", "HIGH only", "Model-only"]
    values = [both, low_only, high_only, neither]
    fig, ax = plt.subplots(figsize=(8.5, 5))
    ax.bar(labels, values, color=[COLORS["poc"], COLORS["company"], COLORS["accent"], COLORS["muted"]])
    ax.set_ylabel("Events in final 100")
    _style(ax, "UC1 Pattern Anchor Mix", "Shows how the final ensemble shortlist relates back to Pattern LOW/HIGH rule anchors.")
    _bar_labels(ax)
    _finish(fig, "14_uc1_pattern_anchor_mix.png")


def chart_15_uc1_cards_vs_decline_scatter() -> None:
    final = _load_csv("results/uc1_event_based/uc1_event_consolidated_results.csv")
    fig, ax = plt.subplots(figsize=(9, 5.5))
    sizes = 35 + final["totalValue"].clip(upper=150).fillna(0) * 1.3
    colors = np.where(final["pattern_cards_per_device_high"] == 1, COLORS["accent"], COLORS["poc"])
    ax.scatter(final["cards_per_device_30d"], final["decline_rate_24h"], s=sizes, c=colors, alpha=0.72, edgecolor="white", linewidth=0.8)
    ax.axvline(4, color=COLORS["company"], linestyle="--", linewidth=1.2, label="Company 24h HIGH threshold value: 4")
    ax.set_xlabel("Cards per device over 30 days")
    ax.set_ylabel("24h decline rate")
    _style(ax, "UC1 Longitudinal Card Accumulation vs Payment Friction", "Bubble size reflects transaction value; orange points also hit Pattern HIGH.")
    ax.legend(frameon=False, loc="lower right")
    _finish(fig, "15_uc1_cards_30d_vs_decline_rate_scatter.png")


def chart_16_uc1_score_family_profile() -> None:
    final = _load_csv("results/uc1_event_based/uc1_event_consolidated_results.csv")
    score_cols = ["best_ecodscore", "best_hbascore", "best_rescore", "best_oscore"]
    labels = ["ECOD", "HBA", "REPCA", "OOSPCA"]
    values = [final[col].median(skipna=True) for col in score_cols]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(labels, values, color=[COLORS["teal"], COLORS["violet"], COLORS["poc"], COLORS["company"]])
    ax.set_ylabel("Median best score in final 100")
    _style(ax, "UC1 Model-Family Score Profile", "Scores are not cross-family comparable; the chart shows each family's median retained anomaly score.")
    _bar_labels(ax, "{:.2f}")
    _finish(fig, "16_uc1_model_family_score_profile.png")


def chart_17_uc1_time_series() -> None:
    final = _load_csv("results/uc1_event_based/uc1_event_consolidated_results.csv")
    final["month"] = pd.to_datetime(final["utcTime"], unit="ms", errors="coerce").dt.to_period("M").astype(str)
    counts = final.groupby("month").size()
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(counts.index, counts.values, marker="o", color=COLORS["poc"], linewidth=2.2)
    ax.fill_between(counts.index, counts.values, color=COLORS["poc"], alpha=0.14)
    ax.set_ylabel("Final shortlisted events")
    ax.tick_params(axis="x", rotation=35)
    _style(ax, "UC1 Final Shortlist Over Time", "Month-level view helps show whether the final review package is concentrated or persistent.")
    _finish(fig, "17_uc1_final_shortlist_monthly_trend.png")


def chart_18_uc2_window_duration_distribution() -> None:
    medium = _load_csv("data/pattern-detected-events/uc2_riic_medium.csv")
    high = _load_csv("data/pattern-detected-events/uc2_riic_high.csv")
    fig, ax = plt.subplots(figsize=(10, 5))
    bins = np.linspace(0, max(medium["window_duration_seconds"].quantile(0.99), high["window_duration_seconds"].quantile(0.99)) / 60, 35)
    ax.hist(medium["window_duration_seconds"] / 60, bins=bins, alpha=0.55, label="MEDIUM", color=COLORS["company"])
    ax.hist(high["window_duration_seconds"] / 60, bins=bins, alpha=0.55, label="HIGH", color=COLORS["accent"])
    ax.set_xlabel("Window duration, minutes (trimmed to p99)")
    ax.set_ylabel("RIIC windows")
    _style(ax, "UC2 RIIC Window Duration Distribution", "Pattern windows vary widely; the POC-ready event stream enables richer sequence timing analysis.")
    ax.legend(frameon=False)
    _finish(fig, "18_uc2_window_duration_histogram.png")


def chart_19_uc2_top_repeat_accounts() -> None:
    high = _load_csv("data/pattern-detected-events/uc2_riic_high.csv")
    top = high.groupby("account_id")["infractions_in_window"].max().sort_values(ascending=False).head(12)
    labels = [f"{idx[:6]}..." for idx in top.index]
    fig, ax = plt.subplots(figsize=(10, 6))
    _horizontal_bar(
        ax,
        labels,
        top.values,
        COLORS["accent"],
        "Max infractions in a HIGH window",
        "UC2 Top Repeat-Offender Accounts",
        "Account IDs are abbreviated; values use Pattern HIGH export.",
    )
    ax.axvline(3, color=COLORS["dark"], linestyle="--", linewidth=1.1)
    _finish(fig, "19_uc2_top_repeat_accounts.png")


def chart_20_uc2_monthly_riic_windows() -> None:
    medium = _load_csv("data/pattern-detected-events/uc2_riic_medium.csv")
    high = _load_csv("data/pattern-detected-events/uc2_riic_high.csv")
    med_counts = medium.assign(month=_parse_month(medium["window_start"])).groupby("month").size()
    high_counts = high.assign(month=_parse_month(high["window_start"])).groupby("month").size()
    months = sorted(set(med_counts.index).union(high_counts.index))
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(months, [med_counts.get(m, 0) for m in months], marker="o", label="MEDIUM", color=COLORS["company"], linewidth=2)
    ax.plot(months, [high_counts.get(m, 0) for m in months], marker="o", label="HIGH", color=COLORS["accent"], linewidth=2)
    ax.set_ylabel("RIIC windows")
    ax.tick_params(axis="x", rotation=35)
    _style(ax, "UC2 Pattern Windows Over Time", "Monthly RIIC volume from company Pattern exports.")
    ax.legend(frameon=False)
    _finish(fig, "20_uc2_monthly_pattern_windows.png")


def chart_21_uc2_duration_vs_infractions() -> None:
    high = _load_csv("data/pattern-detected-events/uc2_riic_high.csv")
    sample = high.nlargest(4000, "infractions_in_window")
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.scatter(sample["window_duration_seconds"] / 60, sample["infractions_in_window"], s=18, alpha=0.35, color=COLORS["accent"], edgecolor="none")
    ax.axhline(3, color=COLORS["dark"], linestyle="--", linewidth=1.1, label="Repeat threshold: 3")
    ax.set_xlabel("Window duration, minutes")
    ax.set_ylabel("Infractions in window")
    _style(ax, "UC2 Infraction Density", "High-infraction windows with short duration are especially strong review candidates.")
    ax.legend(frameon=False)
    _finish(fig, "21_uc2_duration_vs_infractions_scatter.png")


def chart_22_uc3_ruleflagged_vs_final_distributions() -> None:
    rule = _load_csv("results/uc3_event_based/uc3_event_feature_matrix_ruleflagged.csv")
    final = _load_csv("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    columns = ["unique_zips_device_10m", "unique_zips_device_1h", "unique_zips_device_24h", "failed_txns_device_24h"]
    fig, axes = plt.subplots(1, 4, figsize=(14, 4.8), sharey=False)
    for ax, col in zip(axes, columns):
        ax.boxplot(
            [rule[col].dropna(), final[col].dropna()],
            tick_labels=["Rule\nsubset", "Final\nshortlist"],
            patch_artist=True,
            medianprops={"color": COLORS["dark"], "linewidth": 1.4},
            boxprops={"facecolor": "#DFF5EF", "edgecolor": COLORS["poc"]},
            whiskerprops={"color": COLORS["muted"]},
            capprops={"color": COLORS["muted"]},
        )
        if "unique_zips" in col:
            ax.axhline(6, color=COLORS["company"], linestyle="--", linewidth=1)
        ax.set_title(col.replace("_", "\n"), fontsize=10)
        ax.grid(axis="y", color="#E6EAF0")
    fig.suptitle("UC3 Distribution Shift: Rule-Flagged AVS Events vs Final Shortlist", x=0.01, ha="left", fontsize=15, fontweight="bold")
    fig.text(0.01, 0.92, "The final UC3 package keeps ZIP-rule anchors and highlights heavier failed-transaction behavior.", color="#536171", fontsize=10)
    _finish(fig, "22_uc3_rule_subset_vs_final_boxplots.png")


def chart_23_uc3_zip_window_profile() -> None:
    final = _load_csv("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    labels = ["10m", "1h", "24h", "7d"]
    means = [
        final["unique_zips_device_10m"].mean(),
        final["unique_zips_device_1h"].mean(),
        final["unique_zips_device_24h"].mean(),
        final["unique_zips_device_7d"].mean(),
    ]
    p95 = [
        final["unique_zips_device_10m"].quantile(0.95),
        final["unique_zips_device_1h"].quantile(0.95),
        final["unique_zips_device_24h"].quantile(0.95),
        final["unique_zips_device_7d"].quantile(0.95),
    ]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(labels, means, marker="o", linewidth=2.4, color=COLORS["poc"], label="Final shortlist mean")
    ax.plot(labels, p95, marker="o", linewidth=2.0, color=COLORS["gold"], label="Final shortlist p95")
    ax.axhline(6, color=COLORS["company"], linestyle="--", linewidth=1.3, label="Company LOW threshold: 6 ZIPs")
    ax.set_ylabel("Unique ZIPs per device")
    _style(ax, "UC3 ZIP Velocity Across Time Windows", "POC exposes short-window bursts that the 12h-only rule cannot describe.")
    ax.legend(frameon=False)
    _finish(fig, "23_uc3_zip_window_profile_line.png")


def chart_24_uc3_anchor_mix() -> None:
    final = _load_csv("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    both = int(((final["pattern_zip_velocity_low"] == 1) & (final["pattern_zip_velocity_high"] == 1)).sum())
    low_only = int(((final["pattern_zip_velocity_low"] == 1) & (final["pattern_zip_velocity_high"] == 0)).sum())
    high_only = int(((final["pattern_zip_velocity_low"] == 0) & (final["pattern_zip_velocity_high"] == 1)).sum())
    neither = len(final) - both - low_only - high_only
    labels = ["LOW + HIGH", "LOW only", "HIGH only", "Model-only"]
    values = [both, low_only, high_only, neither]
    fig, ax = plt.subplots(figsize=(8.5, 5))
    ax.bar(labels, values, color=[COLORS["poc"], COLORS["company"], COLORS["accent"], COLORS["muted"]])
    ax.set_ylabel("Events in final UC3 shortlist")
    _style(ax, "UC3 Pattern Anchor Mix", "Shows final AVS shortlist relationship to Pattern LOW/HIGH ZIP velocity anchors.")
    _bar_labels(ax)
    _finish(fig, "24_uc3_pattern_anchor_mix.png")


def chart_25_uc3_seconds_between_zip_changes() -> None:
    final = _load_csv("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.hist(final["seconds_since_prev_zip_change"].dropna(), bins=25, color=COLORS["poc"], alpha=0.82)
    ax.set_xlabel("Seconds since previous ZIP change")
    ax.set_ylabel("Events")
    _style(ax, "UC3 ZIP Change Timing", "Many shortlisted events show very rapid ZIP changes, a signal beyond raw 12h ZIP count.")
    _finish(fig, "25_uc3_seconds_between_zip_changes_histogram.png")


def chart_26_uc3_velocity_vs_failures() -> None:
    final = _load_csv("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    fig, ax = plt.subplots(figsize=(9, 5.5))
    colors = np.where(final["pattern_zip_velocity_high"] == 1, COLORS["accent"], COLORS["poc"])
    ax.scatter(final["zip_velocity_10m"], final["failed_txns_device_1h"], s=85, c=colors, alpha=0.75, edgecolor="white", linewidth=0.8)
    ax.set_xlabel("ZIP velocity in 10 minutes")
    ax.set_ylabel("Failed transactions in 1 hour")
    _style(ax, "UC3 ZIP Velocity vs Failed Transactions", "Orange points also hit Pattern HIGH; all points are retained by the 12-model POC ensemble.")
    _finish(fig, "26_uc3_velocity_vs_failures_scatter.png")


def chart_27_uc3_top_devices() -> None:
    flagged = _load_csv("results/uc3_event_based/uc3_all_flagged_devices.csv")
    top = flagged.sort_values("flagged_event_count", ascending=False).head(12)
    labels = [f"{idx[:6]}..." for idx in top["deviceId"]]
    fig, ax = plt.subplots(figsize=(10, 6))
    _horizontal_bar(
        ax,
        labels,
        top["flagged_event_count"].values,
        COLORS["poc"],
        "Flagged event count",
        "UC3 Top Flagged Devices",
        "Device IDs are abbreviated; ranking uses UC3 flagged-device summary.",
    )
    _finish(fig, "27_uc3_top_flagged_devices.png")


def chart_28_cross_uc_combo_counts() -> None:
    cross = _load_csv("results/all_uc_flagged_devices_crosswalk.csv")
    counts = cross["use_cases"].value_counts().head(10)
    labels = counts.index.tolist()
    fig, ax = plt.subplots(figsize=(10, 5.5))
    _horizontal_bar(
        ax,
        labels,
        counts.values,
        COLORS["gold"],
        "Devices",
        "Cross-Use-Case Combination Counts",
        "Combination labels come from the all-UC flagged-device crosswalk.",
    )
    _finish(fig, "28_cross_uc_combination_counts.png")


def chart_29_cross_uc_heatmap() -> None:
    combined = _load_csv("results/all_uc_flagged_devices_combined.csv")
    pivot = pd.crosstab(combined["deviceId"], combined["use_case"]).clip(upper=1)
    ucs = [col for col in ["UC1", "UC3", "UC4"] if col in pivot.columns]
    matrix = pd.DataFrame(0, index=ucs, columns=ucs, dtype=int)
    for a in ucs:
        for b in ucs:
            matrix.loc[a, b] = int(((pivot[a] == 1) & (pivot[b] == 1)).sum())
    fig, ax = plt.subplots(figsize=(7, 6))
    im = ax.imshow(matrix.values, cmap="YlGnBu")
    ax.set_xticks(np.arange(len(ucs)), ucs)
    ax.set_yticks(np.arange(len(ucs)), ucs)
    for i in range(len(ucs)):
        for j in range(len(ucs)):
            ax.text(j, i, f"{matrix.iloc[i, j]:,}", ha="center", va="center", color=COLORS["dark"], fontweight="bold")
    ax.set_title("Flagged Device Overlap Heatmap", loc="left", fontsize=15, fontweight="bold", color=COLORS["dark"], pad=14)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    _finish(fig, "29_cross_uc_device_overlap_heatmap.png")


def chart_30_portfolio_kpi_scorecard() -> None:
    uc1 = _load_csv("results/uc1_event_based/uc1_event_consolidated_results.csv")
    uc3 = _load_csv("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    uc2_counts = _uc2_project_counts()
    uc2_medium = _load_csv("data/pattern-detected-events/uc2_riic_medium.csv")
    uc2_high = _load_csv("data/pattern-detected-events/uc2_riic_high.csv")
    rows = [
        ["UC1", "Cards/device", "2 Pattern thresholds", f"{len(uc1):,} final events", "10-model ensemble"],
        ["UC2", "Inspector-triggered", "2 RIIC stages", f"{uc2_counts.sum():,} ready events", f"{len(uc2_medium):,}/{len(uc2_high):,} MED/HIGH windows"],
        ["UC3", "AVS ZIP testing", "2 Pattern thresholds", f"{len(uc3):,} final events", "12-model ensemble"],
    ]
    fig, ax = plt.subplots(figsize=(12, 4.6))
    ax.axis("off")
    table = ax.table(
        cellText=rows,
        colLabels=["Use case", "Pattern", "Company baseline", "POC output", "POC evidence"],
        cellLoc="left",
        colLoc="left",
        loc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 1.8)
    for (row, col), cell in table.get_celld().items():
        cell.set_edgecolor("#DDE3EA")
        if row == 0:
            cell.set_facecolor(COLORS["dark"])
            cell.get_text().set_color("white")
            cell.get_text().set_fontweight("bold")
        else:
            cell.set_facecolor("#FFFFFF" if row % 2 else COLORS["gray_bg"])
    ax.set_title("UC1-UC3 POC Scorecard", loc="left", fontsize=16, fontweight="bold", color=COLORS["dark"], pad=18)
    ax.text(0, 0.92, "Compact slide summary of company baseline and completed POC evidence.", transform=ax.transAxes, fontsize=10, color="#536171")
    _finish(fig, "30_uc123_poc_scorecard_table.png")


def main() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.titlesize": 15,
            "axes.labelsize": 10,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
        }
    )
    chart_01_program_coverage()
    chart_02_uc1_windows()
    chart_03_uc1_result_volume()
    chart_04_uc1_model_agreement()
    chart_05_uc1_feature_lift()
    chart_06_uc2_data_readiness()
    chart_07_uc2_infraction_intensity()
    chart_08_uc3_windows()
    chart_09_uc3_model_agreement()
    chart_10_uc3_feature_profile()
    chart_11_cross_uc_devices()
    chart_12_uc1_ruleflagged_vs_final_distributions()
    chart_13_uc1_funding_source_mix()
    chart_14_uc1_pattern_anchor_mix()
    chart_15_uc1_cards_vs_decline_scatter()
    chart_16_uc1_score_family_profile()
    chart_17_uc1_time_series()
    chart_18_uc2_window_duration_distribution()
    chart_19_uc2_top_repeat_accounts()
    chart_20_uc2_monthly_riic_windows()
    chart_21_uc2_duration_vs_infractions()
    chart_22_uc3_ruleflagged_vs_final_distributions()
    chart_23_uc3_zip_window_profile()
    chart_24_uc3_anchor_mix()
    chart_25_uc3_seconds_between_zip_changes()
    chart_26_uc3_velocity_vs_failures()
    chart_27_uc3_top_devices()
    chart_28_cross_uc_combo_counts()
    chart_29_cross_uc_heatmap()
    chart_30_portfolio_kpi_scorecard()
    print(f"Wrote comparison graphs to {OUT}")


if __name__ == "__main__":
    main()
