# Implementation Plan — AmbuLink Practical Test (`ING-03`)

- **Candidates (Common Binôme Submission):** Souissi Mohamed Nedhir & Mahdi Hamrouni
- **Subject:** `ING-03 – Analyse prédictive et positionnement de la flotte` (*Predictive analytics: demand forecasting and fleet positioning*)
- **Deadline:** Thursday, December 3, 2026 at 23:59 (`ambulink.contact@gmail.com`)
- **Data Policy:** 100% synthetic/fictitious mission records (`seed=42`) using generic fictional zones (`Zone_A` through `Zone_E`).

---

## 1. Requirements Analysis: PFE Context vs. Recruiter Screening Test

| Dimension | Official PFE Book (`ING-03` — 4–6 Month Internship) | Recruiter Email (Authoritative 3–4h Screening Test) |
| :--- | :--- | :--- |
| **Source** | `pfebooks.com/catalogue/2026/pfe-book-ambulink-2026-2027/` (opened via browser agent; `ING-03` title & category verified; `PFE Book` tab click restricted by `chrome_devtools` MCP permissions) | Email from Hazem Jarboui (CEO, AmbuLink) via `ambulink.contact@gmail.com` on Nov 29, 2026 |
| **Scope** | Full-scale demand forecasting, fleet positioning optimization, and BI dashboards | Generate a CSV of ~3 months of fictitious missions (`date,heure,zone`), predict **next week's mission count per zone**, present **clear visualization**, and **explain the method choice** |
| **Evaluation Criteria** | End-to-end engineering delivery over 4–6 months | **Clarity of reasoning, reproducibility, and sound methodology** proportionate to a 3–4h test |
| **Submission Format** | Internship deliverables | **Public GitHub repository link** OR **a single standalone PDF** (common submission for a binôme; both formats will be produced) |

---

## 2. Project Architecture

All files reside inside `c:\Users\PC Nadir\Music\ambu link test pfe`:

```text
ambu link test pfe/
├── data/
│   └── missions.csv                                                     # Raw CSV with exact schema: date,heure,zone
├── outputs/
│   ├── figures/
│   │   ├── eda_weekday_profile.png                                      # Daily/weekday demand profile by zone
│   │   ├── backtesting_comparison.png                                   # W05–W13 rolling-origin error & tracking
│   │   └── forecast_next_week_by_zone.png                               # Main deliverable: W01–W13 history + W14 forecast
│   ├── tables/
│   │   ├── daily_zone_grid.csv                                          # Complete 455 (date, zone) grid incl. 0-mission days
│   │   ├── eda_zone_summary.csv                                         # Descriptive statistics by zone
│   │   ├── weekly_missions_by_zone.csv                                  # W01–W13 weekly mission counts by zone
│   │   ├── backtest_metrics_summary.csv                                 # Overall Weekly MAE, WAPE, RMSE (W05–W13)
│   │   ├── backtest_metrics_by_zone.csv                                 # Per-zone Weekly MAE & WAPE (W05–W13)
│   │   └── forecast_week14_by_zone.csv                                  # W14 predicted counts & % demand share by zone
│   └── Test_PFE_ING03_Souissi_Mohamed_Nedhir_Mahdi_Hamrouni.pdf         # Single standalone PDF submission
├── src/
│   ├── __init__.py
│   ├── config.py                                                        # Constants, dates, generic zones, paths
│   ├── data_generator.py                                                # Reproducible synthetic mission generator
│   ├── eda.py                                                           # Complete 455-cell grid builder & EDA stats
│   ├── forecasting.py                                                   # 3 forecasting methods (no future leakage)
│   ├── backtesting.py                                                   # Expanding-window backtesting across W05–W13
│   ├── visualization.py                                                 # Clean Matplotlib visualizations
│   └── report_pdf.py                                                    # Standalone PDF report generator (ReportLab)
├── tests/
│   └── test_pipeline.py                                                 # Automated unittest suite
├── run_pipeline.py                                                      # Reproducible single-command pipeline runner
├── requirements.txt
├── .gitignore
├── IMPLEMENTATION_PLAN.md
├── SUBMISSION_EMAIL_DRAFT.md
├── FINAL_WALKTHROUGH.md
└── README.md
```

---

## 3. Dataset Assumptions (`data/missions.csv`)

1. **91-Day Approximation of Three Months (13 Complete Weeks):**
   - **Historical window:** Monday `2026-08-31` through Sunday `2026-11-29` (**91 consecutive days**), used as a clean approximation of three months aligned to **13 complete Monday-to-Sunday weeks (`W01`–`W13`)** so weekly totals contain no partial-week boundary distortion.
   - **Forecast horizon (`semaine suivante`, `W14`):** Monday `2026-11-30` through Sunday `2026-12-06` (7 days).
2. **Exact Raw CSV Schema:**
   - Exact header: `date,heure,zone` (`YYYY-MM-DD`, `HH:MM:SS`, generic zone identifier), sorted chronologically.
3. **Generic Fictional Zones & Purely Synthetic Demand Profiles (`seed=42`):**
   - Five generic fictional zones (`Zone_A`, `Zone_B`, `Zone_C`, `Zone_D`, `Zone_E`) with no geographical names and no implied link to real AmbuLink operations.
   - Daily counts $y_{z,t}$ are sampled from a Poisson / Gamma-Poisson count process parameterized strictly by synthetic baseline level, weekday multipliers (Mon–Sun), and optional mild linear drift:
     - `Zone_A`: High synthetic baseline (~20 missions/day), moderate weekday peak, slight positive linear drift.
     - `Zone_B`: Medium-high baseline (~13 missions/day) with a steady positive linear drift across the 13 weeks.
     - `Zone_C`: Medium stationary baseline (~11 missions/day) with stronger Monday–Friday weights and lower Sunday weight.
     - `Zone_D`: Medium stationary baseline (~9 missions/day) with stronger Friday–Sunday weights.
     - `Zone_E`: Low stationary baseline (~2.0 missions/day) that naturally produces **zero-mission days**, testing sparse count handling.
   - Intraday timestamps (`heure`) are drawn from a simple synthetic diurnal distribution for each generated mission.
4. **Complete Date-Zone Grid (455 Combinations):**
   - Daily aggregation explicitly reindexes onto the full Cartesian product of **91 dates $\times$ 5 zones = 455 combinations**, filling zero-mission `(date, zone)` pairs with `0` before EDA, model fitting, and backtesting.

---

## 4. Exploratory Data Analysis Strategy

- Construct and verify the 455-row daily grid (`sum(daily_counts) == len(raw_csv)` and presence of zero-mission days).
- Compute per-zone daily & weekly summary statistics (total missions, weekly mean, weekly standard deviation, min/max weekly counts, zero-mission day count, weekday profile, and linear weekly slope).

---

## 5. Forecasting Methods (Three Understandable Approaches)

Each method takes a zone's strictly historical daily series up to cutoff $T$ and predicts the next 7 days ($\hat{y}_{z,T+1}\dots\hat{y}_{z,T+7}$), summing them to produce the weekly forecast $\hat{Y}_{z,W+1} = \sum_{h=1}^{7} \hat{y}_{z,T+h}$ (with point forecasts only—no unrequested uncertainty intervals):

1. **Seasonal Naive (`Seasonal_Naive`):**
   - Predicts each day using the previous week's same weekday: $\hat{y}_{z,T+h} = y_{z,T+h-7}$ (so $\hat{Y}_{z,W+1} = Y_{z,W}$).
   - Transparent benchmark; reacts immediately to level shifts but copies single-week random noise.
2. **Four-Week Moving Average (`Moving_Average_4W`):**
   - Predicts each weekday as the average of the same weekday over the last 4 complete weeks: $\hat{y}_{z,T+h} = \frac{1}{4}\sum_{k=1}^{4} y_{z,T+h-7k}$ (so $\hat{Y}_{z,W+1} = \frac{1}{4}\sum_{k=1}^{4} Y_{z,W+1-k}$).
   - Smooths random week-to-week variance effectively on stationary zones, with slight lag when a linear trend is present.
3. **Holt-Winters Additive Weekly Seasonality (`Holt_Winters_Weekly`, `period=7`):**
   - Classical additive level + trend + 7-day seasonal state-space recursion fitted strictly on in-sample historical observations via bounded one-step MSE minimization (`scipy.optimize.minimize`), initialized using only the earliest weeks inside each training window, with non-negative clipping ($\ge 0$).
   - Captures both weekday seasonality and gradual linear drift when supported by sufficient history.

---

## 6. Backtesting & Model Selection Strategy

- **Expanding-Window Rolling-Origin Protocol (`W05` to `W13` — 9 Folds):**
  - Fold 1 trains on `W01–W04` (4 complete weeks = 28 days) and predicts `W05`; Fold 2 trains on `W01–W05` and predicts `W06`; ...; Fold 9 trains on `W01–W12` (84 days) and predicts `W13`.
  - Total evaluation sample: **9 folds $\times$ 5 zones = 45 out-of-sample zone-week predictions**.
  - **Zero Leakage Guarantee:** Parameter initialization, smoothing optimization, and rolling averages use strictly $t \le T_{\text{cutoff}}$ in every fold.
- **Evaluation Metrics:**
  - **Primary:** **Weekly MAE** (missions/week) and **Weekly WAPE** ($\sum |\hat{Y} - Y| / \sum Y \times 100\%$).
  - **Supplementary:** **Weekly RMSE** (missions/week). *(MAPE is excluded as a primary metric due to distortion on smaller counts.)*
- **Final Forecast Output (`W14`):**
  - Select the single best-justified method based on out-of-sample Weekly MAE & WAPE across `W05–W13` and methodological transparency.
  - Refit on all 13 complete weeks (`W01–W13`, 91 days) to output **predicted `W14` mission counts per zone** plus each zone's **percentage share (%) of total predicted `W14` demand** (without inventing fleet sizes or ambulance counts).

---

## 7. Visualization, Documentation & PDF Strategy

1. **Focused Charts (`outputs/figures/`):**
   - `forecast_next_week_by_zone.png` — Primary chart: `W01–W13` weekly historical counts + `W14` point forecast per zone (`Zone_A`–`Zone_E`) and `W14` predicted counts + demand share (%).
   - `backtesting_comparison.png` — Weekly MAE & WAPE comparison across the 3 methods on `W05–W13` + out-of-sample tracking.
   - `eda_weekday_profile.png` — Average missions by weekday and zone across the 91-day sample.
2. **Documentation & Single PDF:**
   - `outputs/Test_PFE_ING03_Souissi_Mohamed_Nedhir_Mahdi_Hamrouni.pdf` — Concise, self-contained PDF report presenting the synthetic dataset design, 3-method comparison, `W05–W13` backtesting results, method justification, `W14` zone forecasts + % demand shares, and main chart.
   - `README.md` and `SUBMISSION_EMAIL_DRAFT.md` consistently crediting **Souissi Mohamed Nedhir** and **Mahdi Hamrouni**.

---

## 8. Validation, GitHub Publication & Final Verification

1. **Automated Tests (`tests/test_pipeline.py`):** Verify exact `date,heure,zone` schema, 91-day window, generic zone names `Zone_A`–`Zone_E`, complete 455-row daily grid including zero-mission days, deterministic reproducibility, strict no-leakage fold boundaries (`W05`–`W13`), non-negative forecasts, demand shares summing to 100%, and valid PNG/PDF outputs.
2. **GitHub Publication & Browser Verification:** Commit clean deliverables to `main`, publish to a public GitHub repository, verify unauthenticated URL access and rendered deliverables via the browser agent (recording any `chrome_devtools` MCP interaction restrictions honestly), and produce `FINAL_WALKTHROUGH.md`.
