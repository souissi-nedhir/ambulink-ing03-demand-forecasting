"""End-to-end deterministic pipeline for the AmbuLink ING-03 practical test."""

from __future__ import annotations

from src.backtesting import (
    generate_week14_forecast,
    run_rolling_origin_backtest,
    select_best_model,
)
from src.config import (
    BACKTEST_BY_ZONE_CSV,
    BACKTEST_PREDICTIONS_CSV,
    BACKTEST_SUMMARY_CSV,
    CANDIDATES_LABEL,
    DAILY_GRID_CSV,
    EDA_SUMMARY_CSV,
    FIG_BACKTEST,
    FIG_EDA_WEEKDAY,
    FIG_FORECAST_W14,
    FIG_HOURLY,
    FORECAST_W14_CSV,
    PDF_REPORT_PATH,
    RAW_MISSIONS_CSV,
    TABLES_DIR,
    WEEKLY_BY_ZONE_CSV,
)
from src.data_generator import save_synthetic_missions
from src.eda import (
    build_complete_daily_grid,
    build_weekly_missions_by_zone,
    compute_hourly_counts,
    compute_weekday_profile,
    compute_zone_summary,
)
from src.report_pdf import build_pdf_report
from src.visualization import (
    plot_backtesting_comparison,
    plot_eda_weekday_profile,
    plot_forecast_next_week_by_zone,
    plot_hourly_histogram,
)


def run_all() -> dict[str, object]:
    """Execute dataset generation, EDA, backtesting, charts, and PDF creation."""
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Synthetic dataset generation
    missions_df = save_synthetic_missions(RAW_MISSIONS_CSV)

    # 2. Complete 455-combination daily table & EDA
    daily_grid = build_complete_daily_grid(missions_df)
    weekly_df = build_weekly_missions_by_zone(daily_grid)
    eda_summary_df = compute_zone_summary(daily_grid, weekly_df)
    weekday_profile_df = compute_weekday_profile(daily_grid)
    hourly_df = compute_hourly_counts(missions_df)

    daily_grid.to_csv(DAILY_GRID_CSV, index=False, encoding="utf-8")
    weekly_df.to_csv(WEEKLY_BY_ZONE_CSV, index=False, encoding="utf-8")
    eda_summary_df.to_csv(EDA_SUMMARY_CSV, index=False, encoding="utf-8")

    # 3. Backtesting across W05..W13 & W14 forecast
    bt_preds_df, bt_summary_df, bt_by_zone_df = run_rolling_origin_backtest(daily_grid)
    best_model = select_best_model(bt_summary_df)
    forecast_w14_df = generate_week14_forecast(daily_grid, best_model)

    bt_preds_df.to_csv(BACKTEST_PREDICTIONS_CSV, index=False, encoding="utf-8")
    bt_summary_df.to_csv(BACKTEST_SUMMARY_CSV, index=False, encoding="utf-8")
    bt_by_zone_df.to_csv(BACKTEST_BY_ZONE_CSV, index=False, encoding="utf-8")
    forecast_w14_df.to_csv(FORECAST_W14_CSV, index=False, encoding="utf-8")

    # 4. Visualizations
    plot_eda_weekday_profile(weekday_profile_df, FIG_EDA_WEEKDAY)
    plot_hourly_histogram(hourly_df, FIG_HOURLY)
    plot_backtesting_comparison(bt_summary_df, bt_by_zone_df, FIG_BACKTEST)
    plot_forecast_next_week_by_zone(weekly_df, forecast_w14_df, FIG_FORECAST_W14)

    # 5. Standalone PDF report
    build_pdf_report(
        eda_summary_df=eda_summary_df,
        backtest_summary_df=bt_summary_df,
        backtest_by_zone_df=bt_by_zone_df,
        forecast_w14_df=forecast_w14_df,
        total_raw_missions=len(missions_df),
        output_path=PDF_REPORT_PATH,
    )

    return {
        "missions_df": missions_df,
        "daily_grid": daily_grid,
        "weekly_df": weekly_df,
        "eda_summary_df": eda_summary_df,
        "hourly_df": hourly_df,
        "bt_summary_df": bt_summary_df,
        "bt_by_zone_df": bt_by_zone_df,
        "best_model": best_model,
        "forecast_w14_df": forecast_w14_df,
    }


if __name__ == "__main__":
    results = run_all()
    print(f"=== Pipeline AmbuLink ING-03 ({CANDIDATES_LABEL}) ===")
    print(f"Raw CSV saved: {RAW_MISSIONS_CSV} ({len(results['missions_df'])} rows)")
    print(
        f"Complete daily table: {len(results['daily_grid'])} combinations "
        f"({int((results['daily_grid']['missions'] == 0).sum())} zero-mission days)"
    )
    print("\nBacktest Summary (W05..W13):")
    print(results["bt_summary_df"].to_string(index=False))
    print(f"\nSelected Method: {results['best_model']}")
    print("\nWeek 14 Forecast by Zone:")
    cols = [
        "zone",
        "hist_weekly_mean",
        "w13_actual_missions",
        "predicted_missions_exact",
        "predicted_missions_rounded",
        "demand_share_pct",
    ]
    print(results["forecast_w14_df"][cols].to_string(index=False))
    print(f"\nStandalone PDF Report: {PDF_REPORT_PATH}")
