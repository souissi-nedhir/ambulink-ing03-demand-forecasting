# Final Walkthrough — AmbuLink Practical Test (`ING-03`)

- **Candidates (Common Binôme Submission):** Souissi Mohamed Nedhir & Mahdi Hamrouni
- **Project:** `ING-03 – Analyse prédictive et positionnement de la flotte` (*Predictive analytics: demand forecasting and fleet positioning*)
- **Public GitHub Repository:** https://github.com/souissi-nedhir/ambulink-ing03-demand-forecasting
- **Standalone PDF Submission:** `outputs/Test_PFE_ING03_Souissi_Mohamed_Nedhir_Mahdi_Hamrouni.pdf`

---

## 1. What Was Implemented

1. **Source & Context Analysis:**
   - Inspected the official AmbuLink 2026–2027 PFE Book page (`https://pfebooks.com/catalogue/2026/pfe-book-ambulink-2026-2027/`) via the browser agent, confirming **`ING-03 : Predictive analytics: demand forecasting and fleet positioning`** (`Data science - Business Intelligence`, 4–6 months).
   - Distinguished the 4–6 month internship scope from the recruiter's authoritative 3–4 hour practical test email (`ambulink.contact@gmail.com`, Nov 29, 2026): generate ~3 months of synthetic missions (`date,heure,zone`), forecast next week's mission count per zone, present a clear visualization, and justify the method choice.
2. **Reproducible Synthetic Dataset (`src/data_generator.py` -> `data/missions.csv`):**
   - Generated **4,995** strictly synthetic individual mission records (`seed = 42`) across **91 consecutive days** (`2026-08-31` Monday to `2026-11-29` Sunday), representing a clean 91-day approximation of three months aligned to **13 complete Monday-to-Sunday weeks (`W01`–`W13`)**.
   - Used exclusively generic fictional zone identifiers (`Zone_A`, `Zone_B`, `Zone_C`, `Zone_D`, `Zone_E`) with exact CSV schema `date,heure,zone`.
3. **Complete 455-Cell Daily Grid & EDA (`src/eda.py`):**
   - Constructed the full Cartesian grid of **91 dates × 5 zones = 455 combinations** (`outputs/tables/daily_zone_grid.csv`), explicitly preserving **20 zero-mission days** in `Zone_E`.
   - Computed daily and weekly descriptive summaries, weekday profiles, and linear weekly slopes per zone.
4. **Three Forecasting Approaches & Leak-Free Rolling-Origin Backtesting (`src/forecasting.py`, `src/backtesting.py`):**
   - Implemented **Seasonal Naive (`Seasonal_Naive`)**, **Four-Week Moving Average (`Moving_Average_4W`)**, and **Holt-Winters Additive Weekly Seasonality (`Holt_Winters_Weekly`, `period = 7`)**.
   - Evaluated all three methods via expanding-window rolling-origin cross-validation across **`W05` to `W13` (9 folds × 5 zones = 45 out-of-sample zone-week evaluations)**, starting with 4 complete weeks (`W01–W04` = 28 days) in Fold 1 and zero future leakage.
   - Ranked models using **Weekly MAE** and **Weekly WAPE** as primary metrics, with **Weekly RMSE** as supplementary.
5. **Visualizations, Documentation & Standalone PDF (`src/visualization.py`, `src/report_pdf.py`):**
   - Produced three focused 300-DPI PNG charts (`forecast_next_week_by_zone.png`, `backtesting_comparison.png`, `eda_weekday_profile.png`).
   - Built a 3-page standalone PDF report (`outputs/Test_PFE_ING03_Souissi_Mohamed_Nedhir_Mahdi_Hamrouni.pdf`), `README.md`, `SUBMISSION_EMAIL_DRAFT.md`, `IMPLEMENTATION_PLAN.md`, and single-command runner `run_pipeline.py`.
6. **Automated Test Suite (`tests/test_pipeline.py`):**
   - Implemented 7 automated `unittest` checks covering CSV schema, generic zone names, deterministic seed reproducibility, the 455-combination daily grid + zero-mission days, analytical baseline properties, strict no-future-leakage invariance, `W05`–`W13` backtesting bounds, and binary validity of generated PNG/PDF deliverables.

---

## 2. Dataset Statistics (`2026-08-31` to `2026-11-29` — 91 Days / 13 Complete Weeks)

- **Total synthetic missions (`data/missions.csv`):** `4,995`
- **Raw CSV columns:** `date,heure,zone`
- **Complete `(date, zone)` grid rows:** `455` (`91 dates × 5 zones`)
- **Zero-mission `(date, zone)` combinations:** `20` (all in low-volume `Zone_E`)

| Zone | Total Missions (91d) | Share (%) | Daily Mean | Daily Std | Zero-Mission Days | Weekly Mean (`W01–W13`) | Weekly Std | Weekly Min–Max | Linear Slope (missions/week) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Zone_A` | 1,811 | 36.26 % | 19.90 | 6.02 | 0 | 139.31 | 12.17 | 123 – 159 | +1.82 |
| `Zone_B` | 1,261 | 25.25 % | 13.86 | 4.41 | 0 | 97.00 | 12.30 | 61 – 106 | +1.55 |
| `Zone_C` | 1,002 | 20.06 % | 11.01 | 4.10 | 0 | 77.08 | 9.73 | 61 – 94 | +0.67 |
| `Zone_D` | 775 | 15.52 % | 8.52 | 3.28 | 0 | 59.62 | 7.59 | 47 – 70 | -0.35 |
| `Zone_E` | 146 | 2.92 % | 1.60 | 1.42 | 20 | 11.23 | 4.19 | 5 – 17 | -0.13 |

---

## 3. Backtesting Comparison & Metrics (`W05` to `W13` — 9 Expanding Folds)

### Overall Out-of-Sample Performance (`45` Zone-Weeks)

| Rank | Method | Zone-Week Evaluations | Weekly MAE (Primary) | Weekly WAPE (Primary) | Weekly RMSE (Supplementary) |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **#1** | **`Moving_Average_4W` (Four-Week Moving Average)** | 45 | **7.244** | **9.29 %** | **9.395** |
| #2 | `Seasonal_Naive` (Previous Week Same Weekday) | 45 | 8.244 | 10.58 % | 10.563 |
| #3 | `Holt_Winters_Weekly` (Additive, `period = 7`) | 45 | 9.178 | 11.77 % | 11.314 |

### Per-Zone Weekly MAE & WAPE (`W05` to `W13`)

| Zone | `Seasonal_Naive` MAE (WAPE) | `Moving_Average_4W` MAE (WAPE) | `Holt_Winters_Weekly` MAE (WAPE) |
| :--- | :---: | :---: | :---: |
| `Zone_A` | 11.44 (8.12 %) | 9.61 (6.82 %) | **8.94 (6.34 %)** |
| `Zone_B` | **4.56 (4.49 %)** | 5.19 (5.12 %) | 7.75 (7.64 %) |
| `Zone_C` | **10.44 (13.53 %)** | 10.58 (13.71 %) | 13.06 (16.91 %) |
| `Zone_D` | 8.67 (14.63 %) | **6.92 (11.68 %)** | 9.83 (16.59 %) |
| `Zone_E` | 6.11 (56.12 %) | **3.92 (35.97 %)** | 6.31 (57.96 %) |

---

## 4. Selected Forecasting Method & Rationale

- **Selected Method:** **`Moving_Average_4W` (Four-Week Moving Average)**.
- **Why it was selected:**
  1. **Lowest overall out-of-sample error:** Reduces Weekly MAE and Weekly WAPE by **12.1%** relative to `Seasonal_Naive` (`7.244` vs. `8.244` MAE; `9.29%` vs. `10.58%` WAPE) and by **21.1%** relative to `Holt_Winters_Weekly` (`7.244` vs. `9.178` MAE; `9.29%` vs. `11.77%` WAPE).
  2. **Bias–variance trade-off on a 3-month (13-week) sample:** Averaging four recent observations of each weekday cuts single-week random count variance by 4x without introducing parameter-estimation instability. While `Holt_Winters_Weekly` achieves the best accuracy on high-volume, steadily trending `Zone_A` (`MAE = 8.94`), estimating level, trend, and 7 seasonal states simultaneously on shorter early training windows (`W05`–`W07`, 28–42 days) or stationary/sparse zones (`Zone_C`, `Zone_D`, `Zone_E`) increases forecast variance.
  3. **Interpretability & operational clarity:** Deterministic, transparent, and parameter-free for short horizons.

---

## 5. Forecast Results by Zone — Next Week `W14` (`2026-11-30` to `2026-12-06`)

| Fictional Zone | Historical Weekly Mean (`W01–W13`) | Most Recent Week (`W13`) | `W14` Predicted Missions (Exact) | `W14` Predicted Missions (Rounded) | Share of Total Predicted Demand (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `Zone_A` | 139.31 | 159 | **149.00** | **149** | 37.51 % |
| `Zone_B` | 97.00 | 99 | **99.25** | **99** | 24.98 % |
| `Zone_C` | 77.08 | 73 | **83.75** | **84** | 21.08 % |
| `Zone_D` | 59.62 | 69 | **56.25** | **56** | 14.16 % |
| `Zone_E` | 11.23 | 14 | **9.00** | **9** | 2.27 % |
| **Total (5 Zones)** | **384.24** | **414** | **397.25** | **397** | **100.00 %** |

*(Reference comparison for `W14` total across methods: `Moving_Average_4W = 397.25`, `Seasonal_Naive = 414.00`, `Holt_Winters_Weekly = 393.24`. No ambulance fleet counts or capacity constraints were assumed.)*

---

## 6. Graph, Data & Report Locations

- **Raw Synthetic CSV (`date,heure,zone`):** `data/missions.csv`
- **Complete 455-Cell Daily Grid CSV:** `outputs/tables/daily_zone_grid.csv`
- **EDA & Backtest & Forecast Tables:**
  - `outputs/tables/eda_zone_summary.csv`
  - `outputs/tables/weekly_missions_by_zone.csv`
  - `outputs/tables/backtest_metrics_summary.csv`
  - `outputs/tables/backtest_metrics_by_zone.csv`
  - `outputs/tables/backtest_weekly_predictions.csv`
  - `outputs/tables/forecast_week14_by_zone.csv`
- **Visualizations (300 DPI PNG):**
  - `outputs/figures/forecast_next_week_by_zone.png` *(Main deliverable chart)*
  - `outputs/figures/backtesting_comparison.png`
  - `outputs/figures/eda_weekday_profile.png`
- **Standalone PDF Report (3 pages):** `outputs/Test_PFE_ING03_Souissi_Mohamed_Nedhir_Mahdi_Hamrouni.pdf`
- **Documentation & Submission Draft:** `README.md`, `IMPLEMENTATION_PLAN.md`, `SUBMISSION_EMAIL_DRAFT.md`

---

## 7. Automated Tests Executed & Verbatim Output

Command executed:
```bash
python -m unittest discover -s tests -v
```

Actual captured test output:
```text
test_01_raw_csv_schema_and_generic_zones (test_pipeline.TestAmbuLinkPipeline.test_01_raw_csv_schema_and_generic_zones)
Raw dataset uses exact schema date,heure,zone and generic Zone_A..Zone_E. ... ok
test_02_deterministic_reproducibility (test_pipeline.TestAmbuLinkPipeline.test_02_deterministic_reproducibility)
Fixed seed produces identical mission datasets across runs. ... ok
test_03_complete_455_date_zone_grid_and_zero_days (test_pipeline.TestAmbuLinkPipeline.test_03_complete_455_date_zone_grid_and_zero_days)
Daily grid contains all 455 (91 x 5) combinations including zero-mission days. ... ok
test_04_forecasting_methods_no_future_leakage (test_pipeline.TestAmbuLinkPipeline.test_04_forecasting_methods_no_future_leakage)
Appending arbitrary future observations never alters predictions at cutoff T. ... ok
test_05_known_analytical_properties_of_baselines (test_pipeline.TestAmbuLinkPipeline.test_05_known_analytical_properties_of_baselines)
Seasonal naive and 4-week MA match exact analytical weekly sums. ... ok
test_06_rolling_origin_backtest_w05_to_w13 (test_pipeline.TestAmbuLinkPipeline.test_06_rolling_origin_backtest_w05_to_w13)
Backtest spans W05..W13 (9 folds x 5 zones = 45 evaluations) with valid metrics. ... ok
test_07_generated_artifacts_on_disk (test_pipeline.TestAmbuLinkPipeline.test_07_generated_artifacts_on_disk)
CSV files, PNG charts, README, and standalone PDF exist and are valid. ... ok

----------------------------------------------------------------------
Ran 7 tests in 1.457s

OK
```

---

## 8. GitHub Repository URL & Verification Status

- **Public GitHub Repository URL:** https://github.com/souissi-nedhir/ambulink-ing03-demand-forecasting
- **Git Push Status:** Created via GitHub REST API (`HTTP 201`, `private: False`) and pushed cleanly to `origin/main`.
- **Browser Agent Verification Result (Reported Honestly per Section B):**
  1. **PFE Book Source (`pfebooks.com`):** `https://pfebooks.com/catalogue/2026/pfe-book-ambulink-2026-2027/` was already open in Chrome (`Tab 8`) and its visible viewport was captured via `screencast_start`/`screencast_stop`, confirming `ING-03 : Predictive analytics: demand forecasting and fleet positioning` and the presence of a `PFE Book` tab. Clicking into the `PFE Book` PDF tab was blocked because interactive tools are disabled in `chrome_devtools` MCP.
  2. **GitHub Repository Browser Check (`chrome_devtools`):** **Not opened in Chrome (`Blocked` by MCP permissions).** In this session's `chrome_devtools` MCP configuration, only `list_pages`, `get_css_styles`, `screencast_start`, `screencast_stop`, and `set_logpoints` are enabled; `new_page`, `navigate_page`, `select_page`, `click`, `take_snapshot`, and `take_screenshot` returned `invalid tool call error (invalid_args) tool <name> is not enabled for server chrome_devtools`. Per instructions (*"Do not claim that a URL was verified unless you actually opened it"*), visual rendering in Chrome is reported as unverified by the browser agent.
  3. **Unauthenticated Public GitHub API Verification:** Verified without authentication (`Authorization` header omitted) via `https://api.github.com/repos/souissi-nedhir/ambulink-ing03-demand-forecasting` and `/git/trees/main?recursive=1` that the repository is public (`private: false`, `HTTP 200`) and all expected CSVs, Python modules, PNG figures, Markdown docs, and the standalone PDF are committed and publicly accessible on `main`.

---

## 9. Limitations & Remaining Manual Action

1. **`chrome_devtools` MCP Tool Permissions:** Interactive browser navigation/snapshot tools (`new_page`, `navigate_page`, `select_page`, `take_snapshot`, `click`) were disabled in MCP settings during execution, preventing automated Chrome tab navigation to click the PFE Book PDF tab and visually browse the pushed GitHub repository in Chrome. You can open https://github.com/souissi-nedhir/ambulink-ing03-demand-forecasting directly in your browser to visually spot-check the rendered `README.md` and PDF before sending your email.
2. **Single Remaining Manual Submission Step:** Reply to the recruiter thread (`ambulink.contact@gmail.com`) before **Thursday, December 3, 2026 at 23:59** using the ready-to-send text in `SUBMISSION_EMAIL_DRAFT.md` (`Objet : Test PFE – ING-03 – Souissi Mohamed Nedhir & Mahdi Hamrouni`), including the public GitHub link (and/or attaching `outputs/Test_PFE_ING03_Souissi_Mohamed_Nedhir_Mahdi_Hamrouni.pdf`).
