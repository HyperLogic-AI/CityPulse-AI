import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "hour",
    "dayofweek",
    "month",
    "is_weekend",
    "temp",
    "rain_1h",
    "snow_1h",
    "clouds_all",
    "lag_1",
    "lag_24",
    "lag_168",
    "rolling_mean_24",
    "rolling_std_24",
    "short_trend",
    "sensor_code",
    "occ_lag_1",
    "speed_lag_1",
]

WEATHER_COLUMNS = ["temp", "rain_1h", "snow_1h", "clouds_all"]
CALENDAR_COLUMNS = ["hour", "dayofweek", "month", "is_weekend"]
LAG_COLUMNS = ["lag_1", "lag_24", "lag_168", "rolling_mean_24", "rolling_std_24", "short_trend"]
STATE_COLUMNS = ["occ_lag_1", "speed_lag_1", "sensor_code"]


def _one_series(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["dt"] = pd.to_datetime(out["date_time"])
    out = out.sort_values("dt").reset_index(drop=True)
    if out["dt"].duplicated().any() or not out["dt"].diff().dropna().eq(pd.Timedelta(hours=1)).all():
        raise ValueError("Input must contain one row per consecutive hour for a single location.")

    out["hour"] = out["dt"].dt.hour
    out["dayofweek"] = out["dt"].dt.dayofweek
    out["month"] = out["dt"].dt.month
    out["is_weekend"] = (out["dayofweek"] >= 5).astype(int)

    lagged = out["traffic_volume"].shift(1)
    out["lag_1"] = lagged
    out["lag_24"] = out["traffic_volume"].shift(24)
    out["lag_168"] = out["traffic_volume"].shift(168)
    out["rolling_mean_24"] = lagged.rolling(24).mean()
    out["rolling_std_24"] = lagged.rolling(24).std()
    out["short_trend"] = lagged - out["traffic_volume"].shift(4)
    if "occupancy" not in out.columns:
        out["occupancy"] = 0.0
    if "speed" not in out.columns:
        out["speed"] = 0.0
    out["occ_lag_1"] = out["occupancy"].shift(1)
    out["speed_lag_1"] = out["speed"].shift(1)
    if "location_id" not in out.columns:
        out["location_id"] = "metro_1"
    out["sensor_code"] = 0
    required = FEATURE_COLUMNS + ["traffic_volume"]
    return out.dropna(subset=required).reset_index(drop=True)


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    if "location_id" not in df.columns:
        return _one_series(df)
    parts = []
    for location, group in df.groupby("location_id", sort=False):
        part = _one_series(group)
        part["location_id"] = location
        parts.append(part)
    if not parts:
        return pd.DataFrame()
    out = pd.concat(parts, ignore_index=True)
    codes, _ = pd.factorize(out["location_id"].astype(str), sort=True)
    out["sensor_code"] = codes.astype(int)
    return out
