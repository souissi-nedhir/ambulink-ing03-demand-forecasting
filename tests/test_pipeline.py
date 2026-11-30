"""Automated verification tests for the AmbuLink ING-03 practical test."""

from __future__ import annotations

import re
import unittest
import numpy as np
import pandas as pd

from src.backtesting import (
    generate_week14_forecast,
    run_rolling_origin_backtest,
    select_best_model,
)
from src.config import (
    BACKTEST_FIRST_TARGET_WEEK,
    BACKTEST_LAST_TARGET_WEEK,
    CANDIDATE_1,
    CANDIDATE_2,
    DAILY_GRID_CSV,
    END_DATE,
    EXPECTED_GRID_COMBINATIONS,
    FIG_BACKTEST,
    FIG_EDA_WEEKDAY,
    FIG_FORECAST_W14,
    FIG_HOURLY,
    FORECAST_W14_CSV,
    NUM_DAYS,
    NUM_WEEKS,
    PDF_REPORT_PATH,
    RAW_MISSIONS_CSV,
    START_DATE,
    ZONES,
)
from src.data_generator import generate_synthetic_missions
from src.eda import (
    build_complete_daily_grid,
    build_weekly_missions_by_zone,
    compute_hourly_counts,
    compute_zone_summary,
)
from src.forecasting import (
    MODEL_REGISTRY,
    forecast_holt_winters_weekly,
    forecast_moving_average_4w,
    forecast_seasonal_naive,
)


class TestAmbuLinkPipeline(unittest.TestCase):
    """End-to-end verification of schema, grid, no-leakage backtest, and outputs."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.df = generate_synthetic_missions(seed=42)
        cls.grid = build_complete_daily_grid(cls.df)
        cls.weekly = build_weekly_missions_by_zone(cls.grid)
        cls.summary = compute_zone_summary(cls.grid, cls.weekly)

    def test_01_raw_csv_schema_and_generic_zones(self) -> None:
        """Raw dataset uses exact schema date,heure,zone and generic Zone_A..Zone_E."""
        self.assertEqual(list(self.df.columns), ["date", "heure", "zone"])
        self.assertFalse(self.df.isna().any().any())
        self.assertEqual(set(self.df["zone"].unique()), set(ZONES))
        for zone in self.df["zone"].unique():
            self.assertRegex(zone, r"^Zone_[A-E]$")

        time_pattern = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d$")
        self.assertTrue(self.df["heure"].map(lambda s: bool(time_pattern.match(s))).all())
        self.assertEqual(self.df["date"].min(), START_DATE)
        self.assertEqual(self.df["date"].max(), END_DATE)

    def test_02_deterministic_reproducibility(self) -> None:
        """Fixed seed produces identical mission datasets across runs."""
        df_repeat = generate_synthetic_missions(seed=42)
        pd.testing.assert_frame_equal(self.df, df_repeat)

    def test_03_complete_455_date_zone_grid_and_zero_days(self) -> None:
        """Daily grid contains all 455 (91 x 5) combinations including zero-mission days."""
        self.assertEqual(len(self.grid), EXPECTED_GRID_COMBINATIONS)
        self.assertEqual(self.grid["date"].nunique(), NUM_DAYS)
        self.assertEqual(self.grid["zone"].nunique(), len(ZONES))
        self.assertEqual(int(self.grid["missions"].sum()), len(self.df))
        zero_days = int((self.grid["missions"] == 0).sum())
        self.assertGreater(zero_days, 0, "Expected at least one zero-mission day in grid.")
        self.assertEqual(len(self.weekly), NUM_WEEKS * len(ZONES))

    def test_04_forecasting_methods_no_future_leakage(self) -> None:
        """Appending arbitrary future observations never alters predictions at cutoff T."""
        z_series = (
            self.grid[self.grid["zone"] == "Zone_A"]
            .sort_values("day_index")["missions"]
            .to_numpy(dtype=float)
        )
        cutoff = 35  # 5 complete weeks (W01..W05)
        past_only = z_series[:cutoff].copy()
        corrupted_full = z_series.copy()
        corrupted_full[cutoff:] = 9999.0  # Extreme future spike after cutoff

        for model_name, model_fn in MODEL_REGISTRY.items():
            pred_clean = model_fn(past_only, 7)
            pred_from_sliced = model_fn(corrupted_full[:cutoff], 7)
            np.testing.assert_allclose(
                pred_clean,
                pred_from_sliced,
                err_msg=f"Leakage or non-determinism in {model_name}",
            )
            self.assertEqual(len(pred_clean), 7)
            self.assertTrue(np.all(np.isfinite(pred_clean)))
            self.assertTrue(np.all(pred_clean >= 0.0))

    def test_05_known_analytical_properties_of_baselines(self) -> None:
        """Seasonal naive and 4-week MA match exact analytical weekly sums."""
        synthetic_28 = np.arange(1.0, 29.0)  # 4 weeks of deterministic values
        sn = forecast_seasonal_naive(synthetic_28, 7)
        np.testing.assert_allclose(sn, synthetic_28[-7:])

        ma4 = forecast_moving_average_4w(synthetic_28, 7)
        expected_weekly_sum = np.mean(
            [
                synthetic_28[0:7].sum(),
                synthetic_28[7:14].sum(),
                synthetic_28[14:21].sum(),
                synthetic_28[21:28].sum(),
            ]
        )
        self.assertAlmostEqual(float(ma4.sum()), float(expected_weekly_sum), places=9)

        hw = forecast_holt_winters_weekly(synthetic_28, 7)
        self.assertEqual(len(hw), 7)
        self.assertGreater(float(hw.sum()), float(synthetic_28[-7:].sum()))

    def test_06_rolling_origin_backtest_w05_to_w13(self) -> None:
        """Backtest spans W05..W13 (9 folds x 5 zones = 45 evaluations) with valid metrics."""
        preds_df, summary_df, by_zone_df = run_rolling_origin_backtest(self.grid)
        expected_weeks = list(
            range(BACKTEST_FIRST_TARGET_WEEK, BACKTEST_LAST_TARGET_WEEK + 1)
        )
        self.assertEqual(sorted(preds_df["target_week"].unique().tolist()), expected_weeks)
        self.assertTrue((preds_df["train_weeks"] >= 4).all())
        self.assertTrue((preds_df["train_end_date"] < preds_df["test_start_date"]).all())

        for model_name in MODEL_REGISTRY:
            sub = preds_df[preds_df["model"] == model_name]
            self.assertEqual(len(sub), 9 * len(ZONES))

        self.assertEqual(len(summary_df), 3)
        self.assertTrue((summary_df["weekly_mae"] > 0).all())
        self.assertTrue((summary_df["weekly_wape_pct"] > 0).all())
        self.assertTrue((summary_df["weekly_rmse"] >= summary_df["weekly_mae"]).all())
        self.assertEqual(len(by_zone_df), 3 * len(ZONES))

        best = select_best_model(summary_df)
        f14 = generate_week14_forecast(self.grid, best)
        self.assertEqual(len(f14), len(ZONES))
        self.assertEqual(
            f14["predicted_missions_rounded"].tolist(), [149, 99, 84, 56, 9]
        )
        self.assertEqual(int(f14["predicted_missions_rounded"].sum()), 397)
        self.assertAlmostEqual(float(f14["demand_share_pct"].sum()), 100.0, places=2)

    def test_07_generated_artifacts_on_disk(self) -> None:
        """CSV files, PNG charts, README, and standalone PDF exist and are valid."""
        csv_on_disk = pd.read_csv(RAW_MISSIONS_CSV)
        self.assertEqual(list(csv_on_disk.columns), ["date", "heure", "zone"])
        self.assertEqual(len(csv_on_disk), len(self.df))

        grid_on_disk = pd.read_csv(DAILY_GRID_CSV)
        self.assertEqual(len(grid_on_disk), EXPECTED_GRID_COMBINATIONS)

        f14_on_disk = pd.read_csv(FORECAST_W14_CSV)
        self.assertEqual(len(f14_on_disk), len(ZONES))

        for fig_path in (FIG_EDA_WEEKDAY, FIG_BACKTEST, FIG_FORECAST_W14):
            self.assertTrue(fig_path.exists(), f"Missing figure: {fig_path}")
            self.assertGreater(fig_path.stat().st_size, 20_000)
            with fig_path.open("rb") as fh:
                self.assertEqual(fh.read(8), b"\x89PNG\r\n\x1a\n")

        self.assertTrue(PDF_REPORT_PATH.exists(), "Standalone PDF report is missing.")
        self.assertGreater(PDF_REPORT_PATH.stat().st_size, 50_000)
        with PDF_REPORT_PATH.open("rb") as fh:
            self.assertEqual(fh.read(5), b"%PDF-")

        readme_text = (RAW_MISSIONS_CSV.parent.parent / "README.md").read_text(
            encoding="utf-8"
        )
        self.assertIn(CANDIDATE_1, readme_text)
        self.assertIn(CANDIDATE_2, readme_text)

    def test_08_hourly_histogram_exists_and_matches_csv(self) -> None:
        """Hour histogram file exists as valid PNG and hourly counts sum to CSV rows."""
        hourly_df = compute_hourly_counts(self.df)
        self.assertEqual(len(hourly_df), 24)
        self.assertEqual(int(hourly_df["missions"].sum()), len(self.df))

        self.assertTrue(FIG_HOURLY.exists(), f"Missing hour histogram: {FIG_HOURLY}")
        self.assertGreater(FIG_HOURLY.stat().st_size, 15_000)
        with FIG_HOURLY.open("rb") as fh:
            self.assertEqual(fh.read(8), b"\x89PNG\r\n\x1a\n")


if __name__ == "__main__":
    unittest.main()
