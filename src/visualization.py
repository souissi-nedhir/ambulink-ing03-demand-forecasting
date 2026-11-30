"""Matplotlib visualizations for EDA, hourly distribution, backtest, and W14 forecast."""

from __future__ import annotations

from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.config import (
    FIG_BACKTEST,
    FIG_EDA_WEEKDAY,
    FIG_FORECAST_W14,
    FIG_HOURLY,
    ZONES,
)
from src.forecasting import MODEL_LABELS_FR

# Colorblind-safe palette for Zone_A .. Zone_E
ZONE_COLORS = {
    "Zone_A": "#1b4f72",
    "Zone_B": "#d95f02",
    "Zone_C": "#1b9e77",
    "Zone_D": "#7570b3",
    "Zone_E": "#e7298a",
}

MODEL_COLORS = {
    "Moving_Average_4W": "#1b4f72",
    "Seasonal_Naive": "#6c7a89",
    "Holt_Winters_Weekly": "#d95f02",
}


def _apply_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 11.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "axes.edgecolor": "#cbd5e1",
            "axes.grid": True,
            "grid.color": "#e2e8f0",
            "grid.linestyle": "--",
            "grid.alpha": 0.7,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )


def plot_eda_weekday_profile(
    weekday_profile_df: pd.DataFrame,
    output_path: Path = FIG_EDA_WEEKDAY,
) -> Path:
    """Plot average daily missions by weekday and relative weekday ratio."""
    _apply_style()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    weekdays_short = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(13.2, 5.0), gridspec_kw={"width_ratios": [1.25, 1.0]}
    )

    for zone in ZONES:
        sub = weekday_profile_df[weekday_profile_df["zone"] == zone].sort_values(
            "weekday_num"
        )
        ax1.plot(
            np.arange(7),
            sub["mean_missions"].to_numpy(dtype=float),
            marker="o",
            linewidth=2.2,
            markersize=5.5,
            color=ZONE_COLORS[zone],
            label=zone,
        )

    ax1.set_xticks(np.arange(7))
    ax1.set_xticklabels(weekdays_short)
    ax1.set_ylabel("Missions moyennes par jour")
    ax1.set_xlabel("Jour de la semaine")
    ax1.set_title("A. Moyenne journalière par jour et par zone (W01–W13)")
    ax1.set_ylim(bottom=0)
    ax1.legend(loc="upper right", frameon=True, facecolor="white", framealpha=0.9)

    pivot = (
        weekday_profile_df.pivot(
            index="zone", columns="weekday_num", values="mean_missions"
        )
        .reindex(index=list(ZONES), columns=list(range(7)))
    )
    norm_matrix = pivot.div(pivot.mean(axis=1), axis=0).to_numpy(dtype=float)

    ax2.grid(False)
    im = ax2.imshow(norm_matrix, cmap="RdBu_r", vmin=0.60, vmax=1.30, aspect="auto")
    ax2.set_xticks(np.arange(7))
    ax2.set_xticklabels(weekdays_short)
    ax2.set_yticks(np.arange(len(ZONES)))
    ax2.set_yticklabels(list(ZONES))
    ax2.set_xlabel("Jour de la semaine")
    ax2.set_title("B. Écart relatif par jour (1.00 = moyenne de la zone)")

    for i in range(len(ZONES)):
        for j in range(7):
            val = norm_matrix[i, j]
            txt_color = "white" if (val < 0.72 or val > 1.20) else "#1e293b"
            ax2.text(
                j,
                i,
                f"{val:.2f}",
                ha="center",
                va="center",
                fontsize=8.8,
                color=txt_color,
                fontweight="bold",
            )

    cbar = fig.colorbar(im, ax=ax2, fraction=0.046, pad=0.04)
    cbar.set_label("Ratio par rapport à la moyenne", fontsize=9)

    fig.suptitle(
        "Analyse exploratoire — Missions par jour de la semaine (31 août – 29 nov. 2026)",
        fontsize=13,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(output_path, dpi=300)
    plt.close(fig)
    return output_path


def plot_hourly_histogram(
    hourly_df: pd.DataFrame,
    output_path: Path = FIG_HOURLY,
) -> Path:
    """Plot histogram of total missions by hour of day (00h..23h, all zones)."""
    _apply_style()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    ordered = hourly_df.sort_values("hour").reset_index(drop=True)
    hours = ordered["hour"].to_numpy(dtype=int)
    counts = ordered["missions"].to_numpy(dtype=int)

    fig, ax = plt.subplots(figsize=(10.5, 3.8))
    bar_colors = [
        "#1b4f72" if 8 <= h <= 19 else "#94a3b8" for h in hours
    ]
    bars = ax.bar(hours, counts, width=0.74, color=bar_colors, edgecolor="white")

    for b in bars:
        hv = int(round(b.get_height()))
        ax.text(
            b.get_x() + b.get_width() / 2,
            hv + 6,
            f"{hv}",
            ha="center",
            va="bottom",
            fontsize=7.8,
            color="#1e293b",
        )

    ax.set_xticks(hours)
    ax.set_xticklabels([f"{h:02d}h" for h in hours], fontsize=8.5)
    ax.set_xlim(-0.7, 23.7)
    ax.set_ylim(0, float(counts.max()) * 1.32)
    ax.set_xlabel("Heure de la journée")
    ax.set_ylabel("Nombre total de missions (91 jours)")
    ax.set_title(
        "Répartition horaire des 4 995 missions fictives (toutes zones confondues)"
    )

    from matplotlib.patches import Patch

    legend_handles = [
        Patch(facecolor="#1b4f72", label="Journée 08h–19h (73,4 % des missions)"),
        Patch(facecolor="#94a3b8", label="Soirée et nuit 20h–07h (26,6 % des missions)"),
    ]
    ax.legend(handles=legend_handles, loc="upper right", frameon=True, facecolor="white")

    fig.tight_layout()
    fig.savefig(output_path, dpi=300)
    plt.close(fig)
    return output_path


def plot_backtesting_comparison(
    summary_df: pd.DataFrame,
    by_zone_df: pd.DataFrame,
    output_path: Path = FIG_BACKTEST,
) -> Path:
    """Plot backtesting metrics (W05..W13) overall and per zone."""
    _apply_style()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    ordered = summary_df.sort_values("rank").reset_index(drop=True)
    models = ordered["model"].tolist()
    short_labels = {
        "Moving_Average_4W": "Moyenne mobile\n4 semaines",
        "Seasonal_Naive": "Dernière semaine",
        "Holt_Winters_Weekly": "Holt-Winters",
    }

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(13.4, 5.2), gridspec_kw={"width_ratios": [1.0, 1.3]}
    )

    x = np.arange(len(models))
    width = 0.35
    mae_vals = ordered["weekly_mae"].to_numpy(dtype=float)
    wape_vals = ordered["weekly_wape_pct"].to_numpy(dtype=float)

    bars1 = ax1.bar(
        x - width / 2,
        mae_vals,
        width=width,
        color="#1b4f72",
        label="MAE hebdo. (missions)",
    )
    bars2 = ax1.bar(
        x + width / 2,
        wape_vals,
        width=width,
        color="#d95f02",
        label="WAPE hebdo. (%)",
    )

    for b in bars1:
        h = b.get_height()
        ax1.text(
            b.get_x() + b.get_width() / 2,
            h + 0.22,
            f"{h:.2f}",
            ha="center",
            va="bottom",
            fontsize=8.8,
            fontweight="bold",
            color="#1b4f72",
        )
    for b in bars2:
        h = b.get_height()
        ax1.text(
            b.get_x() + b.get_width() / 2,
            h + 0.22,
            f"{h:.2f}%",
            ha="center",
            va="bottom",
            fontsize=8.8,
            fontweight="bold",
            color="#b04600",
        )

    ax1.set_xticks(x)
    ax1.set_xticklabels([short_labels[m] for m in models])
    ax1.set_ylabel("Erreur moyenne par semaine (plus bas = meilleur)")
    ax1.set_title("A. Erreur globale sur W05–W13 (45 évaluations)")
    ax1.set_ylim(0, max(wape_vals.max(), mae_vals.max()) * 1.22)
    ax1.legend(loc="upper left", frameon=True, facecolor="white")

    z_idx = np.arange(len(ZONES))
    bar_w = 0.25
    model_order_panel = [
        "Moving_Average_4W",
        "Seasonal_Naive",
        "Holt_Winters_Weekly",
    ]
    for idx, m_key in enumerate(model_order_panel):
        sub = (
            by_zone_df[by_zone_df["model"] == m_key]
            .set_index("zone")
            .reindex(list(ZONES))
        )
        vals = sub["weekly_mae"].to_numpy(dtype=float)
        offset = (idx - 1) * bar_w
        rects = ax2.bar(
            z_idx + offset,
            vals,
            width=bar_w,
            color=MODEL_COLORS[m_key],
            label=MODEL_LABELS_FR[m_key],
        )
        for r in rects:
            hv = r.get_height()
            ax2.text(
                r.get_x() + r.get_width() / 2,
                hv + 0.18,
                f"{hv:.1f}",
                ha="center",
                va="bottom",
                fontsize=7.6,
                color="#1e293b",
            )

    ax2.set_xticks(z_idx)
    ax2.set_xticklabels(list(ZONES))
    ax2.set_ylabel("MAE hebdomadaire (missions / semaine)")
    ax2.set_xlabel("Zone fictive")
    ax2.set_title("B. MAE hebdomadaire par zone sur W05–W13")
    ax2.set_ylim(0, float(by_zone_df["weekly_mae"].max()) * 1.20)
    ax2.legend(loc="upper right", frameon=True, facecolor="white", fontsize=8.8)

    fig.suptitle(
        "Backtesting des 3 méthodes sur les semaines W05 à W13",
        fontsize=13,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(output_path, dpi=300)
    plt.close(fig)
    return output_path


def plot_forecast_next_week_by_zone(
    weekly_df: pd.DataFrame,
    forecast_w14_df: pd.DataFrame,
    output_path: Path = FIG_FORECAST_W14,
) -> Path:
    """Plot main deliverable chart: W01..W13 weekly history + W14 zone forecasts."""
    _apply_style()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(14.0, 5.8), gridspec_kw={"width_ratios": [1.45, 1.0]}
    )

    week_nums_hist = np.arange(1, 14)
    all_week_labels = [f"W{w:02d}" for w in range(1, 14)] + ["W14\n(Prévision)"]

    ax1.axvspan(13.4, 14.6, color="#eef6fb", alpha=0.9, zorder=0)
    ax1.axvline(13.5, color="#94a3b8", linestyle=":", linewidth=1.2)

    f_map = forecast_w14_df.set_index("zone")

    for zone in ZONES:
        w_sub = weekly_df[weekly_df["zone"] == zone].sort_values("week_num")
        y_hist = w_sub["missions"].to_numpy(dtype=float)
        y_pred = float(f_map.loc[zone, "predicted_missions_exact"])
        y_round = int(f_map.loc[zone, "predicted_missions_rounded"])
        color = ZONE_COLORS[zone]

        ax1.plot(
            week_nums_hist,
            y_hist,
            marker="o",
            markersize=4.8,
            linewidth=2.0,
            color=color,
            label=f"{zone} (W14 : {y_round})",
            zorder=3,
        )
        ax1.plot(
            [13, 14],
            [y_hist[-1], y_pred],
            linestyle="--",
            linewidth=2.0,
            color=color,
            zorder=3,
        )
        ax1.scatter(
            [14],
            [y_pred],
            marker="D",
            s=65,
            color=color,
            edgecolor="white",
            linewidth=1.2,
            zorder=5,
        )
        ax1.annotate(
            f"{y_round} ({y_pred:.1f})",
            xy=(14, y_pred),
            xytext=(7, 0),
            textcoords="offset points",
            va="center",
            fontsize=8.6,
            fontweight="bold",
            color=color,
        )

    ax1.set_xticks(np.arange(1, 15))
    ax1.set_xticklabels(all_week_labels, fontsize=8.6)
    ax1.set_xlim(0.7, 15.45)
    ax1.set_ylim(0, float(weekly_df["missions"].max()) * 1.24)
    ax1.set_ylabel("Nombre de missions hebdomadaires")
    ax1.set_xlabel("Semaine (Lundi – Dimanche)")
    ax1.set_title("A. Historique hebdomadaire (W01–W13) et prévision W14 par zone")
    ax1.legend(
        loc="upper left",
        ncol=2,
        frameon=True,
        facecolor="white",
        framealpha=0.94,
        fontsize=8.6,
    )

    # Panel B: Horizontal bar chart of W14 predicted counts + demand share (%)
    ordered_f = forecast_w14_df.set_index("zone").reindex(list(ZONES)[::-1])
    y_pos = np.arange(len(ZONES))
    exact_vals = ordered_f["predicted_missions_exact"].to_numpy(dtype=float)
    round_vals = ordered_f["predicted_missions_rounded"].to_numpy(dtype=int)
    shares = ordered_f["demand_share_pct"].to_numpy(dtype=float)
    hist_means = ordered_f["hist_weekly_mean"].to_numpy(dtype=float)
    colors_rev = [ZONE_COLORS[z] for z in ordered_f.index]

    bars = ax2.barh(
        y_pos,
        exact_vals,
        height=0.56,
        color=colors_rev,
        alpha=0.90,
        label="Prévision W14 (Moyenne mobile 4 semaines)",
    )
    ax2.scatter(
        hist_means,
        y_pos,
        marker="|",
        s=220,
        linewidths=2.4,
        color="#0f172a",
        zorder=5,
        label="Moyenne historique W01–W13",
    )

    for idx, b in enumerate(bars):
        w_val = float(b.get_width())
        # Place label safely to the right of BOTH the bar end and the historical mean tick
        label_x = max(w_val, float(hist_means[idx])) + 4.2
        ax2.text(
            label_x,
            b.get_y() + b.get_height() / 2,
            f"{round_vals[idx]} missions ({shares[idx]:.1f}%)",
            va="center",
            ha="left",
            fontsize=8.9,
            fontweight="bold",
            color="#1e293b",
        )

    total_round = int(forecast_w14_df["predicted_missions_rounded"].sum())

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(list(ordered_f.index), fontweight="bold")
    ax2.set_xlim(0, float(max(exact_vals.max(), hist_means.max())) * 1.44)
    ax2.set_xlabel("Missions prévues sur W14 (30 nov. – 06 déc. 2026)")
    ax2.set_title(
        f"B. Prévision W14 et part de demande (Total : {total_round} missions)"
    )
    ax2.legend(loc="lower right", frameon=True, facecolor="white", fontsize=8.4)

    fig.suptitle(
        "Test PFE AmbuLink (ING-03) — Prévision des missions de la semaine suivante (W14) par zone",
        fontsize=13,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(output_path, dpi=300)
    plt.close(fig)
    return output_path
