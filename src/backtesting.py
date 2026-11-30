"""Expanding-window rolling-origin backtesting (W05..W13) and W14 forecast."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import (
    BACKTEST_FIRST_TARGET_WEEK,
    BACKTEST_LAST_TARGET_WEEK,
    FORECAST_END_DATE,
    FORECAST_START_DATE,
    SEASONAL_PERIOD,
    ZONES,
)
from src.forecasting import MODEL_LABELS_FR, MODEL_REGISTRY


def run_rolling_origin_backtest(
    daily_grid: pd.DataFrame,
    first_target_week: int = BACKTEST_FIRST_TARGET_WEEK,
    last_target_week: int = BACKTEST_LAST_TARGET_WEEK,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Evaluate all three models across expanding folds W05..W13.

    Returns:
        predictions_df: Per-(fold, zone, model) actual vs predicted weekly counts.
        summary_df: Overall Weekly MAE, Weekly WAPE (%), and Weekly RMSE per model.
        by_zone_df: Per-zone Weekly MAE, Weekly WAPE (%), and Weekly RMSE per model.
    """
    records: list[dict[str, object]] = []

    for target_week in range(first_target_week, last_target_week + 1):
        for zone in ZONES:
            z_df = daily_grid[daily_grid["zone"] == zone].sort_values("day_index")
            train_df = z_df[z_df["week_num"] < target_week]
            test_df = z_df[z_df["week_num"] == target_week]

            if len(train_df) < 4 * SEASONAL_PERIOD:
                raise AssertionError(
                    f"Fold W{target_week:02d} ({zone}) has fewer than 28 training days."
                )
            if len(test_df) != SEASONAL_PERIOD:
                raise AssertionError(
                    f"Fold W{target_week:02d} ({zone}) does not have 7 test days."
                )
            if train_df["date"].max() >= test_df["date"].min():
                raise AssertionError("Temporal leakage detected between train and test.")

            y_train = train_df["missions"].to_numpy(dtype=float)
            actual_weekly = float(test_df["missions"].sum())

            for model_key, model_fn in MODEL_REGISTRY.items():
                daily_preds = model_fn(y_train, SEASONAL_PERIOD)
                pred_weekly = float(np.sum(daily_preds))
                err = pred_weekly - actual_weekly

                records.append(
                    {
                        "target_week": target_week,
                        "week_label": f"W{target_week:02d}",
                        "train_weeks": target_week - 1,
                        "train_end_date": str(train_df["date"].max()),
                        "test_start_date": str(test_df["date"].min()),
                        "zone": zone,
                        "model": model_key,
                        "model_label_fr": MODEL_LABELS_FR[model_key],
                        "actual_missions": int(round(actual_weekly)),
                        "predicted_missions": round(pred_weekly, 2),
                        "error": round(err, 2),
                        "abs_error": round(abs(err), 2),
                        "sq_error": round(err * err, 4),
                    }
                )

    predictions_df = pd.DataFrame(records)

    summary_rows: list[dict[str, object]] = []
    for model_key in MODEL_REGISTRY:
        m_sub = predictions_df[predictions_df["model"] == model_key]
        abs_errors = np.abs(
            m_sub["predicted_missions"].to_numpy(dtype=float)
            - m_sub["actual_missions"].to_numpy(dtype=float)
        )
        sq_errors = (
            m_sub["predicted_missions"].to_numpy(dtype=float)
            - m_sub["actual_missions"].to_numpy(dtype=float)
        ) ** 2
        total_actual = float(m_sub["actual_missions"].sum())

        mae = float(np.mean(abs_errors))
        wape_pct = float(100.0 * np.sum(abs_errors) / total_actual)
        rmse = float(np.sqrt(np.mean(sq_errors)))

        summary_rows.append(
            {
                "model": model_key,
                "model_label_fr": MODEL_LABELS_FR[model_key],
                "n_zone_weeks": len(m_sub),
                "weekly_mae": round(mae, 3),
                "weekly_wape_pct": round(wape_pct, 2),
                "weekly_rmse": round(rmse, 3),
            }
        )

    summary_df = (
        pd.DataFrame(summary_rows)
        .sort_values(["weekly_wape_pct", "weekly_mae"])
        .reset_index(drop=True)
    )
    summary_df["rank"] = np.arange(1, len(summary_df) + 1)

    zone_rows: list[dict[str, object]] = []
    for zone in ZONES:
        for model_key in MODEL_REGISTRY:
            zm = predictions_df[
                (predictions_df["zone"] == zone)
                & (predictions_df["model"] == model_key)
            ]
            diffs = zm["predicted_missions"].to_numpy(dtype=float) - zm[
                "actual_missions"
            ].to_numpy(dtype=float)
            total_z = float(zm["actual_missions"].sum())
            zone_rows.append(
                {
                    "zone": zone,
                    "model": model_key,
                    "model_label_fr": MODEL_LABELS_FR[model_key],
                    "weekly_mae": round(float(np.mean(np.abs(diffs))), 2),
                    "weekly_wape_pct": round(
                        float(100.0 * np.sum(np.abs(diffs)) / total_z), 2
                    ),
                    "weekly_rmse": round(float(np.sqrt(np.mean(diffs**2))), 2),
                }
            )
    by_zone_df = pd.DataFrame(zone_rows)

    return predictions_df, summary_df, by_zone_df


def select_best_model(summary_df: pd.DataFrame) -> str:
    """Select the top-ranked forecasting method based on Weekly WAPE and MAE."""
    ordered = summary_df.sort_values(["weekly_wape_pct", "weekly_mae"]).reset_index(
        drop=True
    )
    return str(ordered.loc[0, "model"])


def generate_week14_forecast(
    daily_grid: pd.DataFrame,
    selected_model: str,
) -> pd.DataFrame:
    """Refit on all 13 complete weeks (W01..W13) to predict Week 14 by zone."""
    if selected_model not in MODEL_REGISTRY:
        raise ValueError(f"Unknown model: {selected_model}")

    rows: list[dict[str, object]] = []
    for zone in ZONES:
        z_df = daily_grid[daily_grid["zone"] == zone].sort_values("day_index")
        y_full = z_df["missions"].to_numpy(dtype=float)
        w13_actual = int(z_df[z_df["week_num"] == 13]["missions"].sum())
        hist_weekly_mean = float(
            z_df.groupby("week_num")["missions"].sum().mean()
        )

        all_preds: dict[str, float] = {}
        for m_key, m_fn in MODEL_REGISTRY.items():
            all_preds[m_key] = float(np.sum(m_fn(y_full, SEASONAL_PERIOD)))

        selected_pred = all_preds[selected_model]

        rows.append(
            {
                "zone": zone,
                "forecast_week": "W14",
                "forecast_start": FORECAST_START_DATE,
                "forecast_end": FORECAST_END_DATE,
                "selected_model": selected_model,
                "hist_weekly_mean": round(hist_weekly_mean, 2),
                "w13_actual_missions": w13_actual,
                "predicted_missions_exact": round(selected_pred, 2),
                "predicted_missions_rounded": int(round(selected_pred)),
                "seasonal_naive_w14": round(all_preds["Seasonal_Naive"], 2),
                "moving_average_4w_w14": round(all_preds["Moving_Average_4W"], 2),
                "holt_winters_w14": round(all_preds["Holt_Winters_Weekly"], 2),
            }
        )

    forecast_df = pd.DataFrame(rows)
    total_exact = float(forecast_df["predicted_missions_exact"].sum())
    forecast_df["demand_share_pct"] = (
        100.0 * forecast_df["predicted_missions_exact"] / total_exact
    ).round(2)

    # Adjust final rounding residual by at most 0.01% so shares sum to 100.00%
    diff = round(100.0 - float(forecast_df["demand_share_pct"].sum()), 2)
    if abs(diff) > 0:
        idx_max = int(forecast_df["predicted_missions_exact"].idxmax())
        forecast_df.loc[idx_max, "demand_share_pct"] = round(
            float(forecast_df.loc[idx_max, "demand_share_pct"]) + diff, 2
        )

    return forecast_df
