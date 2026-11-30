"""Centralized configuration for the AmbuLink ING-03 practical test."""

from pathlib import Path

# Project metadata (common binome submission)
CANDIDATE_1 = "Souissi Mohamed Nedhir"
CANDIDATE_2 = "Mahdi Hamrouni"
CANDIDATES_LABEL = f"{CANDIDATE_1} & {CANDIDATE_2}"
PROJECT_CODE = "ING-03"
PROJECT_TITLE = "Analyse prédictive et positionnement de la flotte"

# Reproducibility
RANDOM_SEED = 42

# Calendar configuration:
# 91-day approximation of 3 months aligned to 13 complete Monday-to-Sunday weeks
START_DATE = "2026-08-31"          # Monday (W01 start)
END_DATE = "2026-11-29"            # Sunday (W13 end)
FORECAST_START_DATE = "2026-11-30" # Monday (W14 start)
FORECAST_END_DATE = "2026-12-06"   # Sunday (W14 end)

NUM_DAYS = 91
NUM_WEEKS = 13
SEASONAL_PERIOD = 7

# Generic fictional zones (no real geographical names)
ZONES = ("Zone_A", "Zone_B", "Zone_C", "Zone_D", "Zone_E")
EXPECTED_GRID_COMBINATIONS = NUM_DAYS * len(ZONES)  # 455 combinations

# Expanding-window backtesting configuration:
# W05..W13 (9 folds), guaranteeing >= 4 complete weeks (W01..W04 = 28 days) in Fold 1
BACKTEST_FIRST_TARGET_WEEK = 5
BACKTEST_LAST_TARGET_WEEK = 13

# Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
FIGURES_DIR = OUTPUTS_DIR / "figures"
TABLES_DIR = OUTPUTS_DIR / "tables"

RAW_MISSIONS_CSV = DATA_DIR / "missions.csv"
DAILY_GRID_CSV = TABLES_DIR / "daily_zone_grid.csv"
EDA_SUMMARY_CSV = TABLES_DIR / "eda_zone_summary.csv"
WEEKLY_BY_ZONE_CSV = TABLES_DIR / "weekly_missions_by_zone.csv"
BACKTEST_SUMMARY_CSV = TABLES_DIR / "backtest_metrics_summary.csv"
BACKTEST_BY_ZONE_CSV = TABLES_DIR / "backtest_metrics_by_zone.csv"
BACKTEST_PREDICTIONS_CSV = TABLES_DIR / "backtest_weekly_predictions.csv"
FORECAST_W14_CSV = TABLES_DIR / "forecast_week14_by_zone.csv"

FIG_EDA_WEEKDAY = FIGURES_DIR / "eda_weekday_profile.png"
FIG_HOURLY = FIGURES_DIR / "missions_by_hour.png"
FIG_BACKTEST = FIGURES_DIR / "backtesting_comparison.png"
FIG_FORECAST_W14 = FIGURES_DIR / "forecast_next_week_by_zone.png"

PDF_REPORT_PATH = (
    OUTPUTS_DIR / "Test_PFE_ING03_Souissi_Mohamed_Nedhir_Mahdi_Hamrouni.pdf"
)
