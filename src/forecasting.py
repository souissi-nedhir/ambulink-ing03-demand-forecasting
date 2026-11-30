"""Three understandable forecasting methods for weekly zone mission counts.

All methods accept strictly historical daily counts for a single zone
(ordered chronologically, Monday-aligned complete weeks) and predict the next
7 daily counts (Monday..Sunday), whose sum yields the predicted weekly mission
count for that zone. No future observations are ever used.
"""

from __future__ import annotations

from typing import Callable
import numpy as np
from scipy.optimize import minimize

from src.config import SEASONAL_PERIOD


def forecast_seasonal_naive(
    y_train: np.ndarray, horizon: int = SEASONAL_PERIOD
) -> np.ndarray:
    """Predict each weekday using the previous week's same weekday."""
    y = np.asarray(y_train, dtype=float)
    if y.ndim != 1 or len(y) < SEASONAL_PERIOD:
        raise ValueError(
            f"Seasonal naive requires at least {SEASONAL_PERIOD} historical days."
        )
    last_season = y[-SEASONAL_PERIOD:]
    reps = int(np.ceil(horizon / SEASONAL_PERIOD))
    preds = np.tile(last_season, reps)[:horizon]
    return np.clip(preds, 0.0, None)


def forecast_moving_average_4w(
    y_train: np.ndarray, horizon: int = SEASONAL_PERIOD
) -> np.ndarray:
    """Predict each weekday as the average of the last 4 weeks' same weekday."""
    y = np.asarray(y_train, dtype=float)
    window = 4 * SEASONAL_PERIOD  # 28 days
    if y.ndim != 1 or len(y) < window:
        raise ValueError(
            f"4-week moving average requires at least {window} historical days."
        )
    recent_matrix = y[-window:].reshape(4, SEASONAL_PERIOD)
    weekday_means = recent_matrix.mean(axis=0)
    reps = int(np.ceil(horizon / SEASONAL_PERIOD))
    preds = np.tile(weekday_means, reps)[:horizon]
    return np.clip(preds, 0.0, None)


def _hw_additive_filter(
    y: np.ndarray,
    alpha: float,
    beta_star: float,
    gamma: float,
    m: int = SEASONAL_PERIOD,
) -> tuple[float, float, np.ndarray, np.ndarray]:
    """Run additive Holt-Winters state recursion on historical array y."""
    # Leak-free initialization using only the first 2 weeks inside y
    w1 = y[:m]
    w2 = y[m : 2 * m]
    level = float(np.mean(w1))
    trend = float(np.mean(w2 - w1) / m)

    seasonals = 0.5 * ((w1 - np.mean(w1)) + (w2 - np.mean(w2)))
    seasonals = seasonals - np.mean(seasonals)

    # Ring buffer of the last m seasonal components: season_hist[t % m]
    season_buf = seasonals.copy()
    errors = np.zeros(len(y), dtype=float)

    for t in range(len(y)):
        s_idx = t % m
        s_prev = season_buf[s_idx]
        y_hat = level + trend + s_prev
        err = y[t] - y_hat
        errors[t] = err

        new_level = level + trend + alpha * err
        new_trend = trend + (alpha * beta_star) * err
        new_season = s_prev + gamma * (1.0 - alpha) * err

        level = new_level
        trend = new_trend
        season_buf[s_idx] = new_season

    return level, trend, season_buf, errors


def forecast_holt_winters_weekly(
    y_train: np.ndarray, horizon: int = SEASONAL_PERIOD
) -> np.ndarray:
    """Additive Holt-Winters with weekly seasonality (m=7), fitted on y_train."""
    y = np.asarray(y_train, dtype=float)
    min_len = 4 * SEASONAL_PERIOD  # 28 days minimum
    if y.ndim != 1 or len(y) < min_len:
        raise ValueError(
            f"Holt-Winters weekly requires at least {min_len} historical days."
        )

    m = SEASONAL_PERIOD

    def objective(params: np.ndarray) -> float:
        alpha, beta_star, gamma = float(params[0]), float(params[1]), float(params[2])
        _, _, _, errors = _hw_additive_filter(y, alpha, beta_star, gamma, m=m)
        # Evaluate one-step SSE after the initial 1-week seasonal warm-up
        warm_errors = errors[m:]
        return float(np.dot(warm_errors, warm_errors))

    bounds = [(0.02, 0.50), (0.00, 0.20), (0.01, 0.35)]
    initial_guesses = [
        np.array([0.15, 0.05, 0.10]),
        np.array([0.08, 0.01, 0.08]),
        np.array([0.30, 0.08, 0.15]),
        np.array([0.10, 0.00, 0.05]),
    ]

    best_params = initial_guesses[0]
    best_loss = objective(best_params)

    for guess in initial_guesses:
        res = minimize(
            objective,
            x0=guess,
            method="L-BFGS-B",
            bounds=bounds,
        )
        if np.isfinite(res.fun) and float(res.fun) < best_loss:
            best_loss = float(res.fun)
            best_params = np.asarray(res.x, dtype=float)

    level, trend, season_buf, _ = _hw_additive_filter(
        y,
        alpha=float(best_params[0]),
        beta_star=float(best_params[1]),
        gamma=float(best_params[2]),
        m=m,
    )

    n_obs = len(y)
    preds = np.empty(horizon, dtype=float)
    for step in range(1, horizon + 1):
        s_idx = (n_obs + step - 1) % m
        preds[step - 1] = level + step * trend + season_buf[s_idx]

    return np.clip(preds, 0.0, None)


MODEL_REGISTRY: dict[str, Callable[[np.ndarray, int], np.ndarray]] = {
    "Seasonal_Naive": forecast_seasonal_naive,
    "Moving_Average_4W": forecast_moving_average_4w,
    "Holt_Winters_Weekly": forecast_holt_winters_weekly,
}

MODEL_LABELS_FR: dict[str, str] = {
    "Seasonal_Naive": "Naïf saisonnier (S-1)",
    "Moving_Average_4W": "Moyenne mobile 4 semaines (MM-4S)",
    "Holt_Winters_Weekly": "Holt-Winters additif (saison = 7j)",
}
