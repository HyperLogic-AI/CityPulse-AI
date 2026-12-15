import numpy as np
import pandas as pd

from .forecast import calendar_base, levels_from_bundle


def _row_features(frame, traffic, index):
    window = traffic[index - 24 : index]
    return {
        "hour": frame["hour"].iloc[index],
        "dayofweek": frame["dayofweek"].iloc[index],
        "month": frame["month"].iloc[index],
        "is_weekend": frame["is_weekend"].iloc[index],
        "temp": frame["temp"].iloc[index],
        "rain_1h": frame["rain_1h"].iloc[index],
        "snow_1h": frame["snow_1h"].iloc[index],
        "clouds_all": frame["clouds_all"].iloc[index],
        "lag_1": traffic[index - 1],
        "lag_24": traffic[index - 24],
        "lag_168": traffic[index - 168],
        "rolling_mean_24": float(np.mean(window)),
        "rolling_std_24": float(np.std(window, ddof=1)),
        "short_trend": traffic[index - 1] - traffic[index - 4],
        "sensor_code": frame["sensor_code"].iloc[index] if "sensor_code" in frame.columns else 0,
        "occ_lag_1": frame["occ_lag_1"].iloc[index] if "occ_lag_1" in frame.columns else 0.0,
        "speed_lag_1": frame["speed_lag_1"].iloc[index] if "speed_lag_1" in frame.columns else 0.0,
        "location_id": frame["location_id"].iloc[index] if "location_id" in frame.columns else "metro_1",
    }


def multi_horizon_report(frame: pd.DataFrame, bundle: dict, horizons=(6, 12, 24), stride: int = 168) -> dict:
    """Recursive forecasts on 2026 origins. Weather at the target hour is the observed exogenous value.

    Interval half-widths are scaled by sqrt(step) using the one-step quantile band. That is a
    heuristic for accumulated uncertainty, not a calibrated multi-step interval.
    """
    features = bundle["features"]
    years = frame["dt"].dt.year.to_numpy()
    traffic = frame["traffic_volume"].to_numpy(dtype=float)
    max_h = max(horizons)
    if np.any(years >= 2026):
        origins = [i for i in range(168, len(frame) - max_h + 1, stride) if years[i] >= 2026]
    else:
        start = int(len(frame) * 0.8)
        origins = list(range(max(168, start), len(frame) - max_h + 1, stride))
    if not origins:
        return {"origins": 0, "stride_hours": stride, "horizons": []}

    paths = {h: [] for h in range(1, max_h + 1)}
    cover = {h: [] for h in range(1, max_h + 1)}
    work = traffic.copy()
    for origin in origins:
        work[:] = traffic
        for step in range(1, max_h + 1):
            index = origin + step - 1
            row = pd.DataFrame([_row_features(frame, work, index)])
            median, low, high = levels_from_bundle(bundle, row, row)
            median, low, high = float(median[0]), float(low[0]), float(high[0])
            base_row = calendar_base(bundle, row)
            if base_row is not None:
                # Shrink the learned residual toward the seasonal level as the horizon grows.
                weight = 0.85 ** (step - 1)
                median = float(base_row[0]) + (median - float(base_row[0])) * weight
            factor = float(bundle.get("interval_scale", 1.0)) * float(np.sqrt(step))
            lo = max(0.0, median - (median - min(low, high, median)) * factor)
            hi = median + (max(low, high, median) - median) * factor
            actual = traffic[index]
            paths[step].append(abs(actual - median))
            cover[step].append(lo <= actual <= hi)
            work[index] = median

    rows = []
    for step in horizons:
        rows.append(
            {
                "horizon_hours": int(step),
                "MAE": round(float(np.mean(paths[step])), 2),
                "interval_coverage": round(float(np.mean(cover[step])), 4),
            }
        )
    return {
        "origins": len(origins),
        "stride_hours": stride,
        "weather_assumption": "observed weather at the target hour (exogenous, known)",
        "interval": "one-step quantile band scaled by sqrt(horizon)",
        "horizons": rows,
    }
