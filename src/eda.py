"""Exploratory data analysis and complete date-zone grid construction."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import END_DATE, EXPECTED_GRID_COMBINATIONS, START_DATE, ZONES

WEEKDAY_LABELS_FR = {
    0: "Lundi",
    1: "Mardi",
    2: "Mercredi",
    3: "Jeudi",
    4: "Vendredi",
    5: "Samedi",
    6: "Dimanche",
}


def validate_raw_missions(df: pd.DataFrame) -> None:
    """Validate raw mission schema and basic values."""
    expected_cols = ["date", "heure", "zone"]
    if list(df.columns) != expected_cols:
        raise ValueError(f"Expected columns {expected_cols}, got {list(df.columns)}")
    if df.isna().any().any():
        raise ValueError("Raw missions DataFrame contains missing values.")
    invalid_zones = set(df["zone"].unique()) - set(ZONES)
    if invalid_zones:
        raise ValueError(f"Unexpected zone values found: {sorted(invalid_zones)}")


def build_complete_daily_grid(
    missions_df: pd.DataFrame,
    start_date: str = START_DATE,
    end_date: str = END_DATE,
    zones: tuple[str, ...] = ZONES,
) -> pd.DataFrame:
    """Construct complete 91 x 5 = 455 (date, zone) grid including zero-mission days."""
    validate_raw_missions(missions_df)

    all_dates = pd.date_range(start=start_date, end=end_date, freq="D")
    date_strs = [d.strftime("%Y-%m-%d") for d in all_dates]

    full_index = pd.MultiIndex.from_product(
        [date_strs, list(zones)], names=["date", "zone"]
    )
    observed_counts = (
        missions_df.groupby(["date", "zone"], observed=False)
        .size()
        .rename("missions")
    )

    grid = (
        observed_counts.reindex(full_index, fill_value=0)
        .reset_index()
    )
    grid["missions"] = grid["missions"].astype(int)

    dt_series = pd.to_datetime(grid["date"], format="%Y-%m-%d")
    origin = pd.Timestamp(start_date)
    grid["day_index"] = (dt_series - origin).dt.days.astype(int)
    grid["week_num"] = (grid["day_index"] // 7 + 1).astype(int)
    grid["week_label"] = grid["week_num"].map(lambda w: f"W{w:02d}")
    grid["weekday_num"] = dt_series.dt.weekday.astype(int)
    grid["weekday_name"] = grid["weekday_num"].map(WEEKDAY_LABELS_FR)

    if len(grid) != EXPECTED_GRID_COMBINATIONS:
        raise AssertionError(
            f"Expected {EXPECTED_GRID_COMBINATIONS} grid rows, got {len(grid)}"
        )
    if int(grid["missions"].sum()) != len(missions_df):
        raise AssertionError("Grid sum does not match raw missions row count.")

    return grid.sort_values(["date", "zone"]).reset_index(drop=True)


def build_weekly_missions_by_zone(daily_grid: pd.DataFrame) -> pd.DataFrame:
    """Aggregate daily grid to weekly mission totals per zone (W01..W13)."""
    weekly = (
        daily_grid.groupby(["week_num", "week_label", "zone"], as_index=False)
        .agg(
            week_start=("date", "min"),
            week_end=("date", "max"),
            days_in_week=("date", "count"),
            missions=("missions", "sum"),
        )
        .sort_values(["week_num", "zone"])
        .reset_index(drop=True)
    )
    if (weekly["days_in_week"] != 7).any():
        raise AssertionError("Every historical week must contain exactly 7 days.")
    return weekly


def compute_zone_summary(
    daily_grid: pd.DataFrame, weekly_df: pd.DataFrame
) -> pd.DataFrame:
    """Compute descriptive daily and weekly statistics per fictional zone."""
    total_all = int(daily_grid["missions"].sum())
    rows: list[dict[str, float | int | str]] = []

    for zone in ZONES:
        d_sub = daily_grid[daily_grid["zone"] == zone].sort_values("day_index")
        w_sub = weekly_df[weekly_df["zone"] == zone].sort_values("week_num")

        total_zone = int(d_sub["missions"].sum())
        x_weeks = w_sub["week_num"].to_numpy(dtype=float)
        y_weeks = w_sub["missions"].to_numpy(dtype=float)
        slope = float(np.polyfit(x_weeks, y_weeks, deg=1)[0])

        rows.append(
            {
                "zone": zone,
                "total_missions": total_zone,
                "share_pct": round(100.0 * total_zone / total_all, 2),
                "daily_mean": round(float(d_sub["missions"].mean()), 2),
                "daily_std": round(float(d_sub["missions"].std(ddof=1)), 2),
                "zero_mission_days": int((d_sub["missions"] == 0).sum()),
                "weekly_mean": round(float(w_sub["missions"].mean()), 2),
                "weekly_std": round(float(w_sub["missions"].std(ddof=1)), 2),
                "weekly_min": int(w_sub["missions"].min()),
                "weekly_max": int(w_sub["missions"].max()),
                "weekly_slope_per_week": round(slope, 2),
            }
        )

    return pd.DataFrame(rows)


def compute_weekday_profile(daily_grid: pd.DataFrame) -> pd.DataFrame:
    """Compute average daily missions by zone and day of week."""
    profile = (
        daily_grid.groupby(["zone", "weekday_num", "weekday_name"], as_index=False)
        .agg(mean_missions=("missions", "mean"))
        .sort_values(["zone", "weekday_num"])
        .reset_index(drop=True)
    )
    profile["mean_missions"] = profile["mean_missions"].round(2)
    return profile


def compute_hourly_counts(missions_df: pd.DataFrame) -> pd.DataFrame:
    """Compute mission counts by hour of day (0..23) directly from raw CSV."""
    validate_raw_missions(missions_df)
    hours = missions_df["heure"].str.slice(0, 2).astype(int)
    counts = hours.value_counts().reindex(range(24), fill_value=0)
    total = int(counts.sum())
    df_hour = pd.DataFrame(
        {
            "hour": list(range(24)),
            "hour_label": [f"{h:02d}h" for h in range(24)],
            "missions": counts.to_numpy(dtype=int),
        }
    )
    df_hour["share_pct"] = (100.0 * df_hour["missions"] / max(1, total)).round(2)
    return df_hour
