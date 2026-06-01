from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".mpl-cache"))

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


OUT = ROOT / "results" / "uc134_professional_graph_pack"

COLORS = {
    "ink": "#17212B",
    "muted": "#64748B",
    "grid": "#DDE5EE",
    "bg": "#F7F9FC",
    "uc1": "#029E73",
    "uc3": "#0B7285",
    "uc4": "#7048E8",
    "company": "#3B5BDB",
    "accent": "#D9480F",
    "gold": "#F08C00",
    "rose": "#C2255C",
    "slate": "#495057",
}


def load(path: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / path)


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


def label_bars(ax, fmt="{:,.0f}") -> None:
    for container in ax.containers:
        ax.bar_label(container, fmt=fmt, padding=3, fontsize=8.5, color=COLORS["ink"])


def normalize(s: pd.Series) -> pd.Series:
    s = pd.to_numeric(s, errors="coerce")
    lo, hi = s.min(), s.max()
    if pd.isna(lo) or pd.isna(hi) or hi == lo:
        return pd.Series(np.zeros(len(s)), index=s.index)
    return (s - lo) / (hi - lo)


def month_ms(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, unit="ms", errors="coerce").dt.to_period("M").astype(str)


def heatmap(ax, matrix: pd.DataFrame, title: str, subtitle: str | None = None, cmap="YlGnBu", vmin=None, vmax=None):
    im = ax.imshow(matrix.values, cmap=cmap, vmin=vmin, vmax=vmax)
    ax.set_xticks(np.arange(matrix.shape[1]), matrix.columns, rotation=45, ha="right")
    ax.set_yticks(np.arange(matrix.shape[0]), matrix.index)
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            value = matrix.iloc[i, j]
            text = f"{value:.2f}" if isinstance(value, float) and abs(value) <= 1 else f"{value:,.0f}"
            ax.text(j, i, text, ha="center", va="center", fontsize=8, color=COLORS["ink"], fontweight="bold")
    ax.set_title(title, loc="left", fontsize=15, fontweight="bold", color=COLORS["ink"], pad=14)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=9.5, color=COLORS["muted"])
    return im


def radar_chart(filename: str, title: str, labels: list[str], values: list[float], color: str) -> None:
    angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False).tolist()
    vals = values + values[:1]
    base = [1] * len(labels) + [1]
    ang = angles + angles[:1]
    fig, ax = plt.subplots(figsize=(7.2, 7.2), subplot_kw={"projection": "polar"})
    ax.plot(ang, base, color=COLORS["company"], linewidth=2, label="Rule / baseline anchor")
    ax.fill(ang, base, color=COLORS["company"], alpha=0.08)
    ax.plot(ang, vals, color=color, linewidth=2.7, label="POC final mean")
    ax.fill(ang, vals, color=color, alpha=0.18)
    ax.set_xticks(angles, labels)
    ax.set_yticks([0.5, 1.0, 1.5], ["0.5x", "1.0x", "1.5x"])
    ax.set_title(title, pad=22, fontsize=15, fontweight="bold", color=COLORS["ink"])
    ax.legend(loc="upper right", bbox_to_anchor=(1.32, 1.12), frameon=False)
    finish(fig, filename)


def chart_01_command_center() -> None:
    uc1 = load("results/uc1_event_based/uc1_event_consolidated_results.csv")
    uc3 = load("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    uc4 = load("results/uc4_event_based/uc4_consolidated_sml_results.csv")
    u4all = load("results/uc4_event_based/uc4_consolidated_sml_results_all_3610.csv")
    cross = load("results/all_uc_flagged_devices_crosswalk.csv")
    fig = plt.figure(figsize=(15, 8))
    gs = fig.add_gridspec(2, 4, height_ratios=[0.85, 1.35], hspace=0.45, wspace=0.3)
    metrics = [
        ("UC1 final events", len(uc1), "multi-card device shortlist"),
        ("UC3 final events", len(uc3), "AVS ZIP testing shortlist"),
        ("UC4 final events", len(uc4), "devices-per-card shortlist"),
        ("UC4 all candidates", len(u4all), "expanded anomaly output"),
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
    ax.bar(["UC1", "UC3", "UC4"], [10, 12, 12], color=[COLORS["uc1"], COLORS["uc3"], COLORS["uc4"]])
    ax.set_ylabel("Live anomaly models")
    ax.set_ylim(0, 14)
    style(ax, "Model Ensemble Depth", "UC1, UC3, and UC4 all use multi-model anomaly packages.")
    label_bars(ax)
    ax = fig.add_subplot(gs[1, 2:])
    combo = load("results/all_uc_flagged_devices_combined.csv")
    counts = combo[combo["use_case"].isin(["UC1", "UC3", "UC4"])]["use_case"].value_counts().reindex(["UC1", "UC3", "UC4"]).fillna(0)
    ax.bar(counts.index, counts.values, color=[COLORS["uc1"], COLORS["uc3"], COLORS["uc4"]])
    ax.set_ylabel("Flagged devices")
    style(ax, "Device-Level Review Inventory", f"Crosswalk contains {(cross.uc_count >= 2).sum():,.0f} multi-use-case device(s).")
    label_bars(ax)
    fig.suptitle("UC1 / UC3 / UC4 Professional Fraud Detection Command Center", x=0.02, ha="left", fontsize=20, fontweight="bold", color=COLORS["ink"])
    finish(fig, "01_uc134_command_center.png")


def chart_02_capability_matrix() -> None:
    rows = ["Existing rule baseline", "Longitudinal windows", "Velocity / timing signals", "Payment friction", "Model ensemble", "Device/card review list", "Cross-UC triage"]
    data = pd.DataFrame(
        {
            "UC1": [1, 1, 0.5, 1, 1, 1, 1],
            "UC3": [1, 1, 1, 1, 1, 1, 1],
            "UC4": [0.5, 1, 1, 1, 1, 1, 1],
        },
        index=rows,
    )
    fig, ax = plt.subplots(figsize=(9, 6))
    im = ax.imshow(data.values, cmap="YlGnBu", vmin=0, vmax=1)
    ax.set_xticks(np.arange(data.shape[1]), data.columns)
    ax.set_yticks(np.arange(data.shape[0]), data.index)
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            label = "Full" if data.iloc[i, j] == 1 else "Partial"
            ax.text(j, i, label, ha="center", va="center", fontsize=9, color=COLORS["ink"], fontweight="bold")
    ax.set_title("UC1 / UC3 / UC4 Delivered Capability Matrix", loc="left", fontsize=16, fontweight="bold", color=COLORS["ink"], pad=14)
    ax.text(0, 1.03, "No UC2 included. This matrix covers only the completed card/device fraud packages.", transform=ax.transAxes, fontsize=9.5, color=COLORS["muted"])
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03)
    finish(fig, "02_uc134_capability_matrix.png")


def chart_03_result_funnel() -> None:
    values = {
        "UC1 rule subset": len(load("results/uc1_event_based/uc1_event_feature_matrix_ruleflagged.csv")),
        "UC1 final": len(load("results/uc1_event_based/uc1_event_consolidated_results.csv")),
        "UC3 final": len(load("results/uc3_event_based/uc3_consolidated_sml_results.csv")),
        "UC4 rule subset": len(load("results/uc4_event_based/uc4_event_feature_matrix_ruleflagged.csv")),
        "UC4 overlap>=3": len(load("results/uc4_event_based/uc4_consolidated_sml_results_expanded_overlap3_468.csv")),
        "UC4 final": len(load("results/uc4_event_based/uc4_consolidated_sml_results.csv")),
    }
    fig, ax = plt.subplots(figsize=(12, 6))
    labels = list(values)
    vals = list(values.values())
    colors = [COLORS["uc1"], COLORS["uc1"], COLORS["uc3"], COLORS["uc4"], COLORS["uc4"], COLORS["uc4"]]
    ax.bar(labels, vals, color=colors)
    ax.set_yscale("log")
    ax.set_ylabel("Rows / events, log scale")
    ax.tick_params(axis="x", rotation=25)
    style(ax, "Candidate Funnel Across UC1, UC3, And UC4", "Shows how broad feature/rule outputs become compact review shortlists.")
    label_bars(ax)
    finish(fig, "03_uc134_candidate_funnel.png")


def chart_04_uc1_radar() -> None:
    uc1 = load("results/uc1_event_based/uc1_event_consolidated_results.csv")
    labels = ["1h cards", "24h cards", "30d cards", "Decline", "Add rate", "BIN diversity"]
    values = [
        min(uc1.cards_per_device_1h.mean() / 3, 1.5),
        min(uc1.cards_per_device_24h.mean() / 4, 1.5),
        min(uc1.cards_per_device_30d.mean() / 4, 1.5),
        min(uc1.decline_rate_24h.mean() / 1, 1.5),
        min(uc1.card_add_rate.mean() / 1, 1.5),
        min(uc1.card_bin_diversity_7d.mean() / 4, 1.5),
    ]
    radar_chart("04_uc1_risk_radar.png", "UC1 Risk Radar: Multi-Card Device Pattern", labels, values, COLORS["uc1"])


def chart_05_uc1_spaghetti() -> None:
    uc1 = load("results/uc1_event_based/uc1_event_consolidated_results.csv")
    windows = ["1h", "24h", "7d", "30d"]
    cols = ["cards_per_device_1h", "cards_per_device_24h", "cards_per_device_7d", "cards_per_device_30d"]
    fig, ax = plt.subplots(figsize=(10, 6))
    for _, row in uc1.iterrows():
        color = COLORS["accent"] if row.pattern_cards_per_device_high == 1 else COLORS["uc1"]
        ax.plot(windows, [row[c] for c in cols], color=color, alpha=0.25, linewidth=1)
    ax.plot(windows, uc1[cols].mean(), color=COLORS["ink"], linewidth=3, marker="o", label="Final shortlist mean")
    ax.axhline(3, color=COLORS["company"], linestyle="--", label="LOW: 3 cards")
    ax.axhline(4, color=COLORS["uc4"], linestyle="--", label="HIGH: 4 cards")
    ax.set_ylabel("Cards per device")
    style(ax, "UC1 Longitudinal Card Accumulation Paths", "Each line is a shortlisted event; orange also hits Pattern HIGH.")
    ax.legend(frameon=False, loc="upper left")
    finish(fig, "05_uc1_longitudinal_card_paths.png")


def chart_06_uc1_correlation() -> None:
    uc1 = load("results/uc1_event_based/uc1_event_consolidated_results.csv")
    cols = ["cards_per_device_1h", "cards_per_device_24h", "cards_per_device_30d", "unique_new_cards_24h", "rolling_decline_count", "decline_rate_24h", "card_bin_diversity_7d", "card_add_rate"]
    matrix = uc1[cols].corr().fillna(0)
    fig, ax = plt.subplots(figsize=(10, 8))
    im = heatmap(ax, matrix, "UC1 Correlation Heatmap", "Shows which multi-card and payment-friction signals move together.", cmap="RdYlGn", vmin=-1, vmax=1)
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03)
    finish(fig, "06_uc1_correlation_heatmap.png")


def chart_07_uc1_score_heatmap() -> None:
    uc1 = load("results/uc1_event_based/uc1_event_consolidated_results.csv").head(30)
    score_cols = ["best_ecodscore", "best_hbascore", "best_rescore", "best_oscore"]
    matrix = uc1[score_cols].apply(normalize).fillna(0)
    matrix.index = [f"R{i+1}" for i in range(len(matrix))]
    matrix.columns = ["ECOD", "HBA", "REPCA", "OOSPCA"]
    fig, ax = plt.subplots(figsize=(8, 10))
    im = ax.imshow(matrix.values, cmap="viridis", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(np.arange(matrix.shape[1]), matrix.columns)
    ax.set_yticks(np.arange(matrix.shape[0]), matrix.index)
    ax.set_title("UC1 Top-30 Normalized Model Score Heatmap", loc="left", fontsize=15, fontweight="bold", color=COLORS["ink"], pad=14)
    ax.text(0, 1.02, "Each model-family score is normalized independently for visual comparability.", transform=ax.transAxes, fontsize=9.5, color=COLORS["muted"])
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03)
    finish(fig, "07_uc1_model_score_heatmap.png")


def chart_08_uc1_bubble() -> None:
    uc1 = load("results/uc1_event_based/uc1_event_consolidated_results.csv")
    fig, ax = plt.subplots(figsize=(10, 6))
    sc = ax.scatter(
        uc1.candidate_score,
        uc1.totalValue,
        s=50 + normalize(uc1.failed_txns_device_24h) * 350,
        c=uc1.decline_rate_24h,
        cmap="YlOrRd",
        alpha=0.78,
        edgecolor="white",
        linewidth=0.8,
    )
    ax.set_xlabel("Candidate score")
    ax.set_ylabel("Transaction value")
    style(ax, "UC1 Value-Risk Bubble Chart", "Bubble size = failed transactions; color = decline rate.")
    fig.colorbar(sc, ax=ax, label="Decline rate")
    finish(fig, "08_uc1_value_risk_bubble.png")


def chart_09_uc1_devices() -> None:
    dev = load("results/uc1_event_based/uc1_all_flagged_devices.csv").sort_values("flagged_event_count", ascending=False).head(15)
    fig, ax = plt.subplots(figsize=(10, 7))
    labels = [x[:7] + "..." for x in dev.deviceId]
    y = np.arange(len(labels))
    ax.hlines(y, 0, dev.flagged_event_count, color="#B8C2CC", linewidth=2)
    ax.scatter(dev.flagged_event_count, y, s=125, color=COLORS["uc1"], edgecolor="white")
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlabel("Flagged event count")
    style(ax, "UC1 Top Flagged Devices", "Device-level ranking for investigation handoff.")
    finish(fig, "09_uc1_top_devices_lollipop.png")


def chart_10_uc3_radar() -> None:
    uc3 = load("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    labels = ["10m ZIPs", "1h ZIPs", "24h ZIPs", "Failures", "Decline", "Velocity"]
    values = [
        min(uc3.unique_zips_device_10m.mean() / 6, 1.5),
        min(uc3.unique_zips_device_1h.mean() / 6, 1.5),
        min(uc3.unique_zips_device_24h.mean() / 6, 1.5),
        min(uc3.failed_txns_device_1h.mean() / 6, 1.5),
        min(uc3.decline_rate_24h.mean(), 1.5),
        min(uc3.zip_velocity_10m.mean() / 0.6, 1.5),
    ]
    radar_chart("10_uc3_risk_radar.png", "UC3 Risk Radar: AVS ZIP Testing", labels, values, COLORS["uc3"])


def chart_11_uc3_zip_windows() -> None:
    uc3 = load("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    labels = ["10m", "1h", "24h", "7d"]
    mean = [uc3.unique_zips_device_10m.mean(), uc3.unique_zips_device_1h.mean(), uc3.unique_zips_device_24h.mean(), uc3.unique_zips_device_7d.mean()]
    p95 = [uc3.unique_zips_device_10m.quantile(.95), uc3.unique_zips_device_1h.quantile(.95), uc3.unique_zips_device_24h.quantile(.95), uc3.unique_zips_device_7d.quantile(.95)]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(labels, mean, marker="o", linewidth=2.8, color=COLORS["uc3"], label="Mean")
    ax.plot(labels, p95, marker="o", linewidth=2.2, color=COLORS["gold"], label="P95")
    ax.axhline(6, color=COLORS["company"], linestyle="--", label="Pattern LOW: 6 ZIPs")
    ax.set_ylabel("Unique ZIPs")
    style(ax, "UC3 ZIP Velocity Across Windows", "Short-window ZIP bursts are visible alongside 24h/7d accumulation.")
    ax.legend(frameon=False)
    finish(fig, "11_uc3_zip_window_profile.png")


def chart_12_uc3_correlation() -> None:
    uc3 = load("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    cols = ["unique_zips_device_10m", "unique_zips_device_1h", "unique_zips_device_24h", "failed_txns_device_1h", "decline_rate_24h", "zip_velocity_10m", "seconds_since_prev_zip_change", "new_card_fail_ratio_24h"]
    fig, ax = plt.subplots(figsize=(10, 8))
    im = heatmap(ax, uc3[cols].corr().fillna(0), "UC3 Correlation Heatmap", "Links ZIP velocity, failed transactions, and rapid ZIP changes.", cmap="RdYlGn", vmin=-1, vmax=1)
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03)
    finish(fig, "12_uc3_correlation_heatmap.png")


def chart_13_uc3_quadrants() -> None:
    uc3 = load("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    fig, ax = plt.subplots(figsize=(10, 6))
    colors = np.where(uc3.pattern_zip_velocity_high == 1, COLORS["accent"], COLORS["uc3"])
    ax.scatter(uc3.zip_velocity_10m, uc3.failed_txns_device_1h, s=100, c=colors, alpha=0.78, edgecolor="white")
    ax.axvline(uc3.zip_velocity_10m.median(), color=COLORS["muted"], linestyle="--")
    ax.axhline(uc3.failed_txns_device_1h.median(), color=COLORS["muted"], linestyle="--")
    ax.set_xlabel("ZIP velocity in 10 minutes")
    ax.set_ylabel("Failed transactions in 1 hour")
    style(ax, "UC3 Risk Quadrants: Velocity vs Failure", "Top-right events combine rapid ZIP probing with payment failures.")
    finish(fig, "13_uc3_velocity_failure_quadrants.png")


def chart_14_uc3_timing() -> None:
    uc3 = load("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    fig, ax = plt.subplots(figsize=(9, 6))
    data = np.log1p(uc3.seconds_since_prev_zip_change.dropna())
    parts = ax.violinplot([data], showmeans=True, showmedians=True)
    for body in parts["bodies"]:
        body.set_facecolor(COLORS["uc3"])
        body.set_edgecolor(COLORS["ink"])
        body.set_alpha(0.55)
    for key in ["cmeans", "cmedians", "cbars", "cmins", "cmaxes"]:
        parts[key].set_color(COLORS["ink"])
    ax.set_xticks([1], ["UC3 final shortlist"])
    ax.set_ylabel("log(1 + seconds since previous ZIP change)")
    style(ax, "UC3 ZIP Change Timing Distribution", "Rapid ZIP changes are a direct AVS probing signal.")
    finish(fig, "14_uc3_zip_timing_violin.png")


def chart_15_uc3_devices() -> None:
    dev = load("results/uc3_event_based/uc3_all_flagged_devices.csv").sort_values("flagged_event_count", ascending=False).head(15)
    fig, ax = plt.subplots(figsize=(10, 7))
    labels = [x[:7] + "..." for x in dev.deviceId]
    y = np.arange(len(labels))
    ax.barh(y, dev.flagged_event_count, color=COLORS["uc3"])
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlabel("Flagged event count")
    style(ax, "UC3 Top Flagged Devices", "High-count AVS devices are candidates for focused investigation.")
    for i, v in enumerate(dev.flagged_event_count):
        ax.text(v, i, f" {int(v)}", va="center", fontsize=9)
    finish(fig, "15_uc3_top_devices.png")


def chart_16_uc4_radar() -> None:
    uc4 = load("results/uc4_event_based/uc4_consolidated_sml_results.csv")
    labels = ["24h devices", "30d devices", "Simultaneous", "24h txns", "Decline", "Physical zips"]
    values = [
        min(uc4.devices_per_card_24h.mean() / 4, 1.5),
        min(uc4.devices_per_card_30d.mean() / 4, 1.5),
        min(uc4.simultaneous_devices.mean() / 3, 1.5),
        min(uc4.txns_per_card_24h.mean() / 4, 1.5),
        min(uc4.decline_rate_card_24h.mean(), 1.5),
        min(uc4.physical_card_zips_24h.mean() / 2, 1.5),
    ]
    radar_chart("16_uc4_risk_radar.png", "UC4 Risk Radar: Devices Per Card", labels, values, COLORS["uc4"])


def chart_17_uc4_device_card_paths() -> None:
    uc4 = load("results/uc4_event_based/uc4_consolidated_sml_results.csv")
    windows = ["24h", "7d", "30d"]
    cols = ["devices_per_card_24h", "devices_per_card_7d", "devices_per_card_30d"]
    fig, ax = plt.subplots(figsize=(10, 6))
    for _, row in uc4.iterrows():
        ax.plot(windows, [row[c] for c in cols], color=COLORS["uc4"], alpha=0.22, linewidth=1)
    ax.plot(windows, uc4[cols].mean(), color=COLORS["ink"], linewidth=3, marker="o", label="Final shortlist mean")
    ax.set_ylabel("Devices per card")
    style(ax, "UC4 Devices-Per-Card Accumulation Paths", "Each line is a shortlisted card/device event.")
    ax.legend(frameon=False)
    finish(fig, "17_uc4_devices_per_card_paths.png")


def chart_18_uc4_correlation() -> None:
    uc4 = load("results/uc4_event_based/uc4_consolidated_sml_results.csv")
    cols = ["devices_per_card_24h", "devices_per_card_30d", "accounts_per_card_30d", "simultaneous_devices", "txns_per_card_24h", "failed_txns_card_24h", "decline_rate_card_24h", "physical_card_zips_30d"]
    fig, ax = plt.subplots(figsize=(10, 8))
    im = heatmap(ax, uc4[cols].corr().fillna(0), "UC4 Correlation Heatmap", "Shows relationships among card sharing, simultaneous use, failures, and ZIP spread.", cmap="RdYlGn", vmin=-1, vmax=1)
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03)
    finish(fig, "18_uc4_correlation_heatmap.png")


def chart_19_uc4_quadrants() -> None:
    uc4 = load("results/uc4_event_based/uc4_consolidated_sml_results.csv")
    fig, ax = plt.subplots(figsize=(10, 6))
    sc = ax.scatter(
        uc4.devices_per_card_30d,
        uc4.simultaneous_devices,
        s=60 + normalize(uc4.txns_per_card_24h) * 340,
        c=uc4.physical_card_zips_30d,
        cmap="Purples",
        alpha=0.78,
        edgecolor="white",
    )
    ax.axvline(uc4.devices_per_card_30d.median(), color=COLORS["muted"], linestyle="--")
    ax.axhline(uc4.simultaneous_devices.median(), color=COLORS["muted"], linestyle="--")
    ax.set_xlabel("Devices per card over 30 days")
    ax.set_ylabel("Simultaneous devices")
    style(ax, "UC4 Risk Quadrants: Card Spread vs Simultaneous Use", "Bubble size = 24h transactions; color = physical-card ZIP spread.")
    fig.colorbar(sc, ax=ax, label="Physical-card ZIPs, 30d")
    finish(fig, "19_uc4_device_spread_quadrants.png")


def chart_20_uc4_model_heatmap() -> None:
    uc4 = load("results/uc4_event_based/uc4_consolidated_sml_results.csv").head(30)
    score_cols = ["best_ecodscore", "best_hbascore", "best_rescore", "best_oscore"]
    matrix = uc4[score_cols].apply(normalize).fillna(0)
    matrix.index = [f"R{i+1}" for i in range(len(matrix))]
    matrix.columns = ["ECOD", "HBA", "REPCA", "OOSPCA"]
    fig, ax = plt.subplots(figsize=(8, 10))
    im = ax.imshow(matrix.values, cmap="plasma", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(np.arange(matrix.shape[1]), matrix.columns)
    ax.set_yticks(np.arange(matrix.shape[0]), matrix.index)
    ax.set_title("UC4 Top-30 Normalized Model Score Heatmap", loc="left", fontsize=15, fontweight="bold", color=COLORS["ink"], pad=14)
    ax.text(0, 1.02, "Each score family is normalized independently; blank-like OOSPCA cells indicate missing score values.", transform=ax.transAxes, fontsize=9.5, color=COLORS["muted"])
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03)
    finish(fig, "20_uc4_model_score_heatmap.png")


def chart_21_uc4_devices() -> None:
    dev = load("results/uc4_event_based/uc4_all_flagged_devices_summary.csv").sort_values("flagged_event_count", ascending=False).head(15)
    fig, ax = plt.subplots(figsize=(10, 7))
    labels = [x[:7] + "..." for x in dev.deviceId]
    y = np.arange(len(labels))
    ax.hlines(y, 0, dev.flagged_event_count, color="#B8C2CC", linewidth=2)
    ax.scatter(dev.flagged_event_count, y, s=125, color=COLORS["uc4"], edgecolor="white")
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlabel("Flagged event count")
    style(ax, "UC4 Top Flagged Devices", "Device-level summary of cards appearing across many devices.")
    finish(fig, "21_uc4_top_devices_lollipop.png")


def chart_22_uc4_physical_card_zip() -> None:
    uc4 = load("results/uc4_event_based/uc4_consolidated_sml_results.csv")
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(uc4.physical_card_devices_30d, uc4.physical_card_zips_30d, s=80 + normalize(uc4.candidate_score) * 260, color=COLORS["uc4"], alpha=0.72, edgecolor="white")
    ax.set_xlabel("Physical-card devices, 30d")
    ax.set_ylabel("Physical-card ZIPs, 30d")
    style(ax, "UC4 Physical Card Spread", "Shows whether the same physical card appears across both devices and billing ZIPs.")
    finish(fig, "22_uc4_physical_card_spread.png")


def chart_23_cross_uc_overlap() -> None:
    combined = load("results/all_uc_flagged_devices_combined.csv")
    pivot = pd.crosstab(combined.deviceId, combined.use_case).clip(upper=1)
    ucs = [c for c in ["UC1", "UC3", "UC4"] if c in pivot.columns]
    matrix = pd.DataFrame(0, index=ucs, columns=ucs, dtype=int)
    for a in ucs:
        for b in ucs:
            matrix.loc[a, b] = int(((pivot[a] == 1) & (pivot[b] == 1)).sum())
    fig, ax = plt.subplots(figsize=(8, 7))
    im = heatmap(ax, matrix, "Cross-Use-Case Device Overlap Matrix", "Diagonal = devices in each use case; off-diagonal = shared devices.", cmap="PuBuGn")
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03)
    finish(fig, "23_cross_uc_overlap_matrix.png")


def chart_24_triage_quadrant() -> None:
    combined = load("results/all_uc_flagged_devices_combined.csv")
    combined = combined[combined.use_case.isin(["UC1", "UC3", "UC4"])].copy()
    colors = combined.use_case.map({"UC1": COLORS["uc1"], "UC3": COLORS["uc3"], "UC4": COLORS["uc4"]})
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(
        combined.flagged_event_count,
        combined.max_candidate_score.fillna(0),
        s=60 + normalize(combined.avg_overlap_count.fillna(0)) * 300,
        c=colors,
        alpha=0.75,
        edgecolor="white",
    )
    ax.axvline(combined.flagged_event_count.median(), color=COLORS["muted"], linestyle="--")
    ax.axhline(combined.max_candidate_score.fillna(0).median(), color=COLORS["muted"], linestyle="--")
    ax.set_xlabel("Flagged event count")
    ax.set_ylabel("Max candidate score")
    style(ax, "UC1 / UC3 / UC4 Device Triage Quadrant", "Top-right devices combine volume and severity; bubble size reflects model overlap.")
    handles = [plt.Line2D([0], [0], marker="o", color="w", label=k, markerfacecolor=v, markersize=9) for k, v in {"UC1": COLORS["uc1"], "UC3": COLORS["uc3"], "UC4": COLORS["uc4"]}.items()]
    ax.legend(handles=handles, frameon=False)
    finish(fig, "24_cross_uc_device_triage_quadrant.png")


def chart_25_scorecard_table() -> None:
    uc1 = load("results/uc1_event_based/uc1_event_consolidated_results.csv")
    uc3 = load("results/uc3_event_based/uc3_consolidated_sml_results.csv")
    uc4 = load("results/uc4_event_based/uc4_consolidated_sml_results.csv")
    rows = [
        ["UC1", "Multiple cards per device", "3 cards/1h, 4 cards/24h", f"{len(uc1):,} final events", "10-model ensemble"],
        ["UC3", "AVS ZIP testing", "6-8 ZIPs/12h", f"{len(uc3):,} final events", "12-model ensemble"],
        ["UC4", "Multiple devices per card", "No MTA threshold configured", f"{len(uc4):,} final events", "12-model ensemble"],
    ]
    fig, ax = plt.subplots(figsize=(13, 4.7))
    ax.axis("off")
    table = ax.table(cellText=rows, colLabels=["Use case", "Fraud pattern", "Company baseline", "POC output", "Evidence"], cellLoc="left", colLoc="left", loc="center")
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 1.8)
    for (row, _), cell in table.get_celld().items():
        cell.set_edgecolor("#DDE3EA")
        if row == 0:
            cell.set_facecolor(COLORS["ink"])
            cell.get_text().set_color("white")
            cell.get_text().set_fontweight("bold")
        else:
            cell.set_facecolor("#FFFFFF" if row % 2 else COLORS["bg"])
    ax.set_title("UC1 / UC3 / UC4 POC Scorecard", loc="left", fontsize=17, fontweight="bold", color=COLORS["ink"], pad=18)
    ax.text(0, 0.92, "UC2 intentionally excluded. This scorecard covers only the completed card/device fraud use cases.", transform=ax.transAxes, fontsize=10, color=COLORS["muted"])
    finish(fig, "25_uc134_scorecard_table.png")


def main() -> None:
    plt.rcParams.update({"font.family": "DejaVu Sans", "figure.facecolor": "white"})
    chart_01_command_center()
    chart_02_capability_matrix()
    chart_03_result_funnel()
    chart_04_uc1_radar()
    chart_05_uc1_spaghetti()
    chart_06_uc1_correlation()
    chart_07_uc1_score_heatmap()
    chart_08_uc1_bubble()
    chart_09_uc1_devices()
    chart_10_uc3_radar()
    chart_11_uc3_zip_windows()
    chart_12_uc3_correlation()
    chart_13_uc3_quadrants()
    chart_14_uc3_timing()
    chart_15_uc3_devices()
    chart_16_uc4_radar()
    chart_17_uc4_device_card_paths()
    chart_18_uc4_correlation()
    chart_19_uc4_quadrants()
    chart_20_uc4_model_heatmap()
    chart_21_uc4_devices()
    chart_22_uc4_physical_card_zip()
    chart_23_cross_uc_overlap()
    chart_24_triage_quadrant()
    chart_25_scorecard_table()
    print(f"Wrote UC1/UC3/UC4 professional graph pack to {OUT}")


if __name__ == "__main__":
    main()
