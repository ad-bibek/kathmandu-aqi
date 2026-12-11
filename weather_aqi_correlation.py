"""
Open-Meteo Weather vs. Kathmandu US AQI — Correlation Analysis
==============================================================
Fetches 1 year of daily Kathmandu US AQI (Open-Meteo Air Quality API) and
aligned daily meteorological observations (Open-Meteo Historical Weather API)
to quantify Pearson (r) and Spearman (rho) correlations, lag-1 rain washout
effects, and rainy vs. dry day AQI differences.

Note: Weather variables are used for diagnostic correlation analysis only and
are intentionally kept outside the univariate Prophet forecasting baseline.
"""

from __future__ import annotations

import json
import math
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import requests

LAT = 27.7172
LON = 85.3240
TIMEZONE = "Asia/Kathmandu"


def _two_tailed_p_from_r(r: float, n: int) -> float:
    """Approximate two-tailed p-value for correlation r with sample size n."""
    if n <= 2 or abs(r) >= 1.0:
        return 0.0 if abs(r) >= 1.0 else 1.0
    try:
        from scipy import stats  # type: ignore

        t_stat = r * math.sqrt((n - 2) / max(1e-12, 1.0 - r * r))
        return float(2.0 * stats.t.sf(abs(t_stat), df=n - 2))
    except ImportError:
        # Normal approximation to Student-t (accurate for n >= 30)
        t_stat = abs(r) * math.sqrt((n - 2) / max(1e-12, 1.0 - r * r))
        return float(math.erfc(t_stat / math.sqrt(2.0)))


def fetch_daily_aqi(start_date: str, end_date: str) -> pd.DataFrame:
    """Fetch hourly US AQI from Open-Meteo Air Quality API and aggregate daily."""
    url = (
        "https://air-quality-api.open-meteo.com/v1/air-quality"
        f"?latitude={LAT}&longitude={LON}"
        f"&hourly=us_aqi&start_date={start_date}&end_date={end_date}"
        f"&timezone={TIMEZONE}"
    )
    resp = requests.get(url, timeout=20)
    resp.raise_for_status()
    hourly = resp.json()["hourly"]
    df = pd.DataFrame(
        {
            "datetime": pd.to_datetime(hourly["time"]),
            "us_aqi": pd.to_numeric(hourly["us_aqi"], errors="coerce"),
        }
    ).dropna()
    df["date"] = df["datetime"].dt.normalize()
    daily = (
        df.groupby("date", as_index=False)["us_aqi"]
        .agg(aqi_mean="mean", aqi_max="max")
    )
    return daily


def fetch_daily_weather(start_date: str, end_date: str) -> pd.DataFrame:
    """Fetch daily meteorological variables from Open-Meteo Historical Archive API."""
    url = (
        "https://archive-api.open-meteo.com/v1/archive"
        f"?latitude={LAT}&longitude={LON}"
        f"&start_date={start_date}&end_date={end_date}"
        "&daily=temperature_2m_max,temperature_2m_min,precipitation_sum,windspeed_10m_max"
        f"&timezone={TIMEZONE}"
    )
    resp = requests.get(url, timeout=20)
    resp.raise_for_status()
    daily = resp.json()["daily"]
    return pd.DataFrame(
        {
            "date": pd.to_datetime(daily["time"]).normalize(),
            "temp_max": pd.to_numeric(daily["temperature_2m_max"], errors="coerce"),
            "temp_min": pd.to_numeric(daily["temperature_2m_min"], errors="coerce"),
            "rain": pd.to_numeric(daily["precipitation_sum"], errors="coerce"),
            "wind": pd.to_numeric(daily["windspeed_10m_max"], errors="coerce"),
        }
    ).dropna()


def run_correlation_analysis(days: int = 365, output_json: Path | None = None) -> dict:
    """Run full Pearson, Spearman, lag-1, and rainy-vs-dry correlation analysis."""
    end_dt = date.today() - timedelta(days=2)  # archive API lags by ~1-2 days
    start_dt = end_dt - timedelta(days=days - 1)
    start_str, end_str = start_dt.isoformat(), end_dt.isoformat()

    aqi_df = fetch_daily_aqi(start_str, end_str)
    weather_df = fetch_daily_weather(start_str, end_str)
    merged = pd.merge(aqi_df, weather_df, on="date", how="inner").sort_values("date").reset_index(drop=True)
    merged["rain_lag1"] = merged["rain"].shift(1)

    features = [
        ("rain", "Precipitation (mm)"),
        ("rain_lag1", "Previous-Day Precipitation (mm)"),
        ("wind", "Max Wind Speed (km/h)"),
        ("temp_max", "Max Temperature (°C)"),
        ("temp_min", "Min Temperature (°C)"),
    ]

    correlations = []
    for col, label in features:
        sub = merged[["aqi_mean", col]].dropna()
        n = len(sub)
        r_pearson = float(sub["aqi_mean"].corr(sub[col], method="pearson"))
        r_spearman = float(sub["aqi_mean"].corr(sub[col], method="spearman"))
        correlations.append(
            {
                "variable": col,
                "label": label,
                "n_days": n,
                "pearson_r": round(r_pearson, 4),
                "pearson_p": round(_two_tailed_p_from_r(r_pearson, n), 6),
                "spearman_rho": round(r_spearman, 4),
                "spearman_p": round(_two_tailed_p_from_r(r_spearman, n), 6),
            }
        )

    rainy = merged[merged["rain"] > 5.0]["aqi_mean"]
    dry = merged[merged["rain"] <= 5.0]["aqi_mean"]
    rainy_mean = float(rainy.mean()) if len(rainy) else None
    dry_mean = float(dry.mean()) if len(dry) else None
    pct_diff = (
        round(((rainy_mean - dry_mean) / dry_mean) * 100.0, 2)
        if rainy_mean is not None and dry_mean
        else None
    )

    results = {
        "location": {"city": "Kathmandu", "lat": LAT, "lon": LON},
        "window": {"start_date": start_str, "end_date": end_str, "aligned_days": int(len(merged))},
        "note": "Open-Meteo weather features analyzed for correlation only; kept out of univariate Prophet model.",
        "correlations_vs_daily_mean_us_aqi": correlations,
        "rainy_vs_dry_comparison": {
            "threshold_mm": 5.0,
            "rainy_days": int(len(rainy)),
            "rainy_mean_aqi": round(rainy_mean, 2) if rainy_mean is not None else None,
            "dry_days": int(len(dry)),
            "dry_mean_aqi": round(dry_mean, 2) if dry_mean is not None else None,
            "pct_change_on_rainy_days": pct_diff,
        },
    }

    if output_json is not None:
        output_json.write_text(json.dumps(results, indent=2), encoding="utf-8")

    return results


def main() -> None:
    out_path = Path(__file__).with_name("correlation_results.json")
    results = run_correlation_analysis(days=365, output_json=out_path)

    w = results["window"]
    print(f"Kathmandu Open-Meteo Weather–AQI Correlation ({w['start_date']} to {w['end_date']}, n={w['aligned_days']} days)")
    print("-" * 86)
    print(f"{'Variable':<34} {'Pearson r':>10} {'p-value':>10} {'Spearman ρ':>12} {'p-value':>10}")
    print("-" * 86)
    for row in results["correlations_vs_daily_mean_us_aqi"]:
        print(
            f"{row['label']:<34} {row['pearson_r']:>+10.4f} {row['pearson_p']:>10.4g} "
            f"{row['spearman_rho']:>+12.4f} {row['spearman_p']:>10.4g}"
        )
    print("-" * 86)
    rvd = results["rainy_vs_dry_comparison"]
    print(
        f"Rainy (>5mm, n={rvd['rainy_days']}): mean AQI = {rvd['rainy_mean_aqi']} | "
        f"Dry (<=5mm, n={rvd['dry_days']}): mean AQI = {rvd['dry_mean_aqi']} "
        f"({rvd['pct_change_on_rainy_days']:+.2f}%)"
    )
    print(f"Saved results to {out_path}")


if __name__ == "__main__":
    main()
