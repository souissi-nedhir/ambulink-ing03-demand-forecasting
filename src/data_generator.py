"""Synthetic ambulance mission dataset generator (100% fictional data).

Generates individual mission records over a 91-day period (13 complete
Monday-to-Sunday weeks from 2026-08-31 to 2026-11-29) across five generic
fictional zones (Zone_A through Zone_E) with exact CSV schema:
    date,heure,zone
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import numpy as np
import pandas as pd

from src.config import (
    END_DATE,
    RAW_MISSIONS_CSV,
    RANDOM_SEED,
    START_DATE,
    ZONES,
)


@dataclass(frozen=True)
class SyntheticZoneSpec:
    """Purely mathematical parameters defining synthetic daily demand."""

    name: str
    start_daily_rate: float
    end_daily_rate: float
    weekday_weights: tuple[float, float, float, float, float, float, float]
    gamma_shape: float = 30.0


# Synthetic zone specifications:
# - Distinct baselines across Zone_A..Zone_E
# - Weekday profiles (Monday..Sunday, normalized internally to mean 1.0)
# - Mild linear drift in Zone_A and Zone_B; stationary baselines in Zone_C..Zone_E
# - Low baseline in Zone_E so zero-mission days naturally occur
SYNTHETIC_ZONE_SPECS: tuple[SyntheticZoneSpec, ...] = (
    SyntheticZoneSpec(
        name="Zone_A",
        start_daily_rate=18.5,
        end_daily_rate=22.5,
        weekday_weights=(1.12, 1.10, 1.08, 1.06, 1.04, 0.84, 0.76),
        gamma_shape=35.0,
    ),
    SyntheticZoneSpec(
        name="Zone_B",
        start_daily_rate=11.0,
        end_daily_rate=17.0,
        weekday_weights=(1.06, 1.05, 1.04, 1.02, 1.03, 0.92, 0.88),
        gamma_shape=35.0,
    ),
    SyntheticZoneSpec(
        name="Zone_C",
        start_daily_rate=11.5,
        end_daily_rate=11.5,
        weekday_weights=(1.18, 1.15, 1.14, 1.12, 1.07, 0.72, 0.62),
        gamma_shape=30.0,
    ),
    SyntheticZoneSpec(
        name="Zone_D",
        start_daily_rate=8.5,
        end_daily_rate=8.5,
        weekday_weights=(0.84, 0.85, 0.88, 0.93, 1.14, 1.22, 1.14),
        gamma_shape=30.0,
    ),
    SyntheticZoneSpec(
        name="Zone_E",
        start_daily_rate=1.8,
        end_daily_rate=1.8,
        weekday_weights=(1.08, 1.05, 1.02, 1.00, 1.05, 0.95, 0.85),
        gamma_shape=20.0,
    ),
)

# Synthetic 24-hour distribution for generating plausible timestamps (00h..23h)
HOURLY_WEIGHTS = np.array(
    [
        0.015, 0.012, 0.010, 0.010, 0.012, 0.020,  # 00h - 05h
        0.032, 0.048, 0.064, 0.070, 0.068, 0.064,  # 06h - 11h
        0.056, 0.054, 0.058, 0.060, 0.062, 0.064,  # 12h - 17h
        0.058, 0.052, 0.042, 0.030, 0.022, 0.017,  # 18h - 23h
    ],
    dtype=float,
)
HOURLY_PROBS = HOURLY_WEIGHTS / HOURLY_WEIGHTS.sum()


def generate_synthetic_missions(
    start_date: str = START_DATE,
    end_date: str = END_DATE,
    seed: int = RANDOM_SEED,
) -> pd.DataFrame:
    """Generate a reproducible DataFrame of synthetic missions (date, heure, zone)."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start=start_date, end=end_date, freq="D")
    n_days = len(dates)

    spec_map = {spec.name: spec for spec in SYNTHETIC_ZONE_SPECS}
    if tuple(spec_map.keys()) != ZONES:
        raise ValueError("SYNTHETIC_ZONE_SPECS must match ZONES order.")

    records: list[tuple[str, str, str]] = []

    for day_idx, dt in enumerate(dates):
        date_str = dt.strftime("%Y-%m-%d")
        weekday = dt.weekday()  # 0 = Monday .. 6 = Sunday
        progress = day_idx / max(1, n_days - 1)

        for zone_name in ZONES:
            spec = spec_map[zone_name]
            weights = np.asarray(spec.weekday_weights, dtype=float)
            norm_weights = weights / weights.mean()

            base_level = (
                spec.start_daily_rate
                + (spec.end_daily_rate - spec.start_daily_rate) * progress
            )
            expected_rate = base_level * norm_weights[weekday]

            # Gamma-Poisson sampling for realistic daily count variation
            noisy_rate = rng.gamma(
                shape=spec.gamma_shape,
                scale=expected_rate / spec.gamma_shape,
            )
            n_missions = int(rng.poisson(lam=noisy_rate))

            if n_missions == 0:
                continue

            hours = rng.choice(24, size=n_missions, p=HOURLY_PROBS)
            minutes = rng.integers(0, 60, size=n_missions)
            seconds = rng.integers(0, 60, size=n_missions)

            for h, m, s in zip(hours, minutes, seconds):
                records.append((date_str, f"{int(h):02d}:{int(m):02d}:{int(s):02d}", zone_name))

    df = pd.DataFrame(records, columns=["date", "heure", "zone"])
    df = df.sort_values(["date", "heure", "zone"], kind="mergesort").reset_index(drop=True)
    return df


def save_synthetic_missions(
    output_path: Path = RAW_MISSIONS_CSV,
    seed: int = RANDOM_SEED,
) -> pd.DataFrame:
    """Generate and write synthetic missions CSV with exact schema date,heure,zone."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df = generate_synthetic_missions(seed=seed)
    df.to_csv(output_path, index=False, encoding="utf-8")
    return df
