"""Hourly weather for Istanbul from the Open-Meteo archive (ERA5, CC BY 4.0)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import requests

URL = "https://archive-api.open-meteo.com/v1/archive"
VARS = ["temperature_2m", "precipitation", "wind_speed_10m", "wind_gusts_10m"]


def fetch(start: str = "2023-03-01", end: str = "2023-06-30") -> pd.DataFrame:
    r = requests.get(
        URL,
        params={"latitude": 41.02, "longitude": 28.97, "start_date": start, "end_date": end,
                "hourly": ",".join(VARS), "timezone": "Europe/Istanbul"},
        headers={"User-Agent": "istanbul-toplu-tasima/0.1 (educational data analysis)"},
        timeout=60,
    )
    r.raise_for_status()
    df = pd.DataFrame(r.json()["hourly"])
    df["time"] = pd.to_datetime(df["time"])
    df.insert(0, "date", df["time"].dt.normalize())
    df.insert(1, "hour", df["time"].dt.hour)
    return df.drop(columns="time")


def save_weather(out_dir: Path) -> Path:
    path = out_dir / "weather.parquet"
    fetch().to_parquet(path, index=False)
    return path
