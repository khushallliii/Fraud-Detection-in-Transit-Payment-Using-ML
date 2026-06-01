"""Generate the requested UC1, UC3, and UC4 report charts."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "requested_uc1_uc3_uc4_charts"

COLORS = {
    "uc1": "#284b63",
    "uc3": "#b45f06",
    "uc4": "#3c6e47",
    "accent": "#9b2226",
    "gray": "#6b7280",
    "light": "#d9e2ec",
}


def style_ax(ax: plt.Axes) -> None:
    ax.grid(axis="y", alpha=0.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def save(fig: plt.Figure, name: str) -> None:
    fig.tight_layout()
    fig.savefig(OUT_DIR / name, dpi=180, bbox_inches="tight")
    plt.close(fig)


def add_labels(ax: plt.Axes, bars, suffix: str = "") -> None:
    for bar in bars:
        height = bar.get_height()
        ax.annotate(
            f"{height:,.2f}{suffix}" if not float(height).is_integer() else f"{height:,.0f}{suffix}",
            xy=(bar.get_x() + bar.get_width() / 2, height),
            xytext=(0, 4),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=9,
        )


def chart_uc1_agreement() -> None:
    labels = ["Flagged by all\n10 models", "Flagged by\n9 of 10 models"]
    values = [72, 28]
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(labels, values, color=[COLORS["uc1"], COLORS["gray"]])
    ax.set_title(
        "UC1: Strong cross-model agreement in final suspicious events",
        loc="left",
        fontweight="bold",
    )
    ax.set_ylabel("Number of events")
    ax.set_ylim(0, 82)
    add_labels(ax, bars)
    style_ax(ax)
    save(fig, "01_uc1_ensemble_agreement.png")


def chart_uc1_feature_profile() -> None:
    labels = ["1h", "24h", "7d", "30d"]
    values = [3.76, 4.31, 4.73, 5.28]
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    bars = ax.bar(labels, values, color=COLORS["uc1"])
    ax.axhline(3, color=COLORS["accent"], linestyle="--", linewidth=1.8, label="1h threshold = 3")
    ax.axhline(4, color="#0f766e", linestyle="--", linewidth=1.8, label="24h threshold = 4")
    ax.set_title(
        "UC1: Suspicious events exceed short- and long-window card thresholds",
        loc="left",
        fontweight="bold",
    )
    ax.set_ylabel("Mean cards per device")
    ax.set_ylim(0, 6.2)
    add_labels(ax, bars)
    ax.legend(frameon=False, loc="upper left")
    style_ax(ax)
    save(fig, "02_uc1_card_threshold_profile.png")


def chart_uc1_declines() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8))
    bars = axes[0].bar(["rolling_decline_count"], [7.52], color=COLORS["uc1"])
    axes[0].set_ylabel("Mean count")
    axes[0].set_ylim(0, 9)
    add_labels(axes[0], bars)
    style_ax(axes[0])

    bars = axes[1].bar(["decline_rate_24h"], [90.7], color=COLORS["accent"])
    axes[1].set_ylabel("Percent")
    axes[1].set_ylim(0, 100)
    add_labels(axes[1], bars, "%")
    style_ax(axes[1])

    fig.suptitle(
        "UC1: High decline rates indicate likely stolen-card testing",
        x=0.02,
        ha="left",
        fontweight="bold",
        fontsize=13,
    )
    save(fig, "03_uc1_decline_behavior.png")


def chart_uc3_funnel() -> None:
    labels = ["Full event\npopulation", "Final\nshortlist"]
    values = [3_510_325, 54]
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(labels, values, color=[COLORS["uc3"], COLORS["accent"]])
    ax.set_yscale("log")
    ax.set_ylabel("Events, log scale")
    ax.set_title(
        "UC3: From 3.5M events to 54 highly suspicious ZIP-probing cases",
        loc="left",
        fontweight="bold",
    )
    for bar, value in zip(bars, values, strict=True):
        ax.annotate(
            f"{value:,}",
            xy=(bar.get_x() + bar.get_width() / 2, value),
            xytext=(0, 5),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    style_ax(ax)
    save(fig, "04_uc3_population_to_shortlist.png")


def chart_uc3_core_features() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    count_labels = ["unique_zips\n10m", "failed_txns\n1h"]
    count_values = [6.93, 7.63]
    bars = axes[0].bar(count_labels, count_values, color=COLORS["uc3"])
    axes[0].set_ylabel("Mean count")
    axes[0].set_ylim(0, 9)
    add_labels(axes[0], bars)
    style_ax(axes[0])

    rate_labels = ["decline_rate\n24h", "new_card_fail\nratio 24h"]
    rate_values = [96.5, 97.7]
    bars = axes[1].bar(rate_labels, rate_values, color=COLORS["accent"])
    axes[1].set_ylabel("Percent")
    axes[1].set_ylim(0, 105)
    add_labels(axes[1], bars, "%")
    style_ax(axes[1])

    fig.suptitle(
        "UC3: Suspicious events combine rapid ZIP churn with repeated payment failures",
        x=0.02,
        ha="left",
        fontweight="bold",
        fontsize=13,
    )
    save(fig, "05_uc3_zip_churn_payment_failures.png")


def chart_uc3_high_vs_low() -> None:
    metrics = [
        "ZIPs in\n10 min",
        "failed txns\n1h",
        "decline\nrate %",
        "seconds since\nprior event",
    ]
    high = [9.15, 9.77, 99.23, 40.37]
    low = [6.22, 6.95, 95.6, 65.83]
    x = np.arange(len(metrics))
    width = 0.36
    fig, ax = plt.subplots(figsize=(11, 5.5))
    high_bars = ax.bar(x - width / 2, high, width, label="HIGH-rule", color=COLORS["accent"])
    low_bars = ax.bar(x + width / 2, low, width, label="LOW-only", color=COLORS["uc3"])
    ax.set_xticks(x)
    ax.set_xticklabels(metrics)
    ax.set_ylabel("Metric value")
    ax.set_title(
        "UC3: HIGH-rule events are more compressed, failure-heavy, and geographically extreme",
        loc="left",
        fontweight="bold",
    )
    ax.legend(frameon=False)
    add_labels(ax, high_bars)
    add_labels(ax, low_bars)
    style_ax(ax)
    save(fig, "06_uc3_high_rule_vs_low_only.png")


def chart_uc4_funnel() -> None:
    labels = ["Full event\nmatrix", "Rule-flagged\nsubset", "Final\nshortlist"]
    values = [3_510_018, 162_981, 250]
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    bars = ax.bar(labels, values, color=[COLORS["uc4"], COLORS["gray"], COLORS["accent"]])
    ax.set_yscale("log")
    ax.set_ylabel("Events, log scale")
    ax.set_title(
        "UC4: Screening millions of events down to 250 suspicious card cases",
        loc="left",
        fontweight="bold",
    )
    for bar, value in zip(bars, values, strict=True):
        ax.annotate(
            f"{value:,}",
            xy=(bar.get_x() + bar.get_width() / 2, value),
            xytext=(0, 5),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    style_ax(ax)
    save(fig, "07_uc4_screening_funnel.png")


def chart_uc4_device_spread() -> None:
    labels = [
        "devices/card\n24h",
        "devices/card\n7d",
        "devices/card\n30d",
        "physical card\ndevices 24h",
    ]
    values = [7.624, 8.416, 8.804, 7.964]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    bars = ax.bar(labels, values, color=COLORS["uc4"])
    ax.set_ylabel("Mean devices")
    ax.set_ylim(0, 10)
    ax.set_title(
        "UC4: Suspicious cards show strong multi-device spread across time windows",
        loc="left",
        fontweight="bold",
    )
    add_labels(ax, bars)
    style_ax(ax)
    save(fig, "08_uc4_multi_device_spread.png")


def chart_uc4_new_vs_vaultreuse() -> None:
    metrics = ["rows", "mean\namount", "decline\nrate %", "devices/card\n24h", "mean\noverlap"]
    new = [155, 32.7468, 16.25, 10.6581, 7.0968]
    vault = [95, 20.6095, 46.58, 2.6737, 5.0]
    x = np.arange(len(metrics))
    width = 0.36
    fig, ax = plt.subplots(figsize=(11, 5.5))
    new_bars = ax.bar(x - width / 2, new, width, label="New", color=COLORS["uc4"])
    vault_bars = ax.bar(x + width / 2, vault, width, label="VaultReuse", color=COLORS["accent"])
    ax.set_xticks(x)
    ax.set_xticklabels(metrics)
    ax.set_ylabel("Metric value")
    ax.set_title(
        "UC4: New card events dominate the strongest suspicious clusters",
        loc="left",
        fontweight="bold",
    )
    ax.legend(frameon=False)
    add_labels(ax, new_bars)
    add_labels(ax, vault_bars)
    style_ax(ax)
    save(fig, "09_uc4_new_vs_vaultreuse.png")


def chart_uc4_top_card_clusters() -> None:
    labels = [
        "629017:0703:02482",
        "275156:1182:02912",
        "124348:9317:01841",
        "580306:7677:02114",
    ]
    values = [39, 27, 25, 17]
    y = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(10, 5.2))
    bars = ax.barh(y, values, color=COLORS["uc4"])
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlabel("Suspicious events")
    ax.set_title(
        "UC4: A few card clusters account for a large share of suspicious events",
        loc="left",
        fontweight="bold",
    )
    for bar in bars:
        width = bar.get_width()
        ax.annotate(
            f"{width:,.0f}",
            xy=(width, bar.get_y() + bar.get_height() / 2),
            xytext=(5, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontsize=9,
        )
    ax.grid(axis="x", alpha=0.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    save(fig, "10_uc4_top_card_clusters.png")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    chart_uc1_agreement()
    chart_uc1_feature_profile()
    chart_uc1_declines()
    chart_uc3_funnel()
    chart_uc3_core_features()
    chart_uc3_high_vs_low()
    chart_uc4_funnel()
    chart_uc4_device_spread()
    chart_uc4_new_vs_vaultreuse()
    chart_uc4_top_card_clusters()
    print(f"Wrote charts to {OUT_DIR.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
