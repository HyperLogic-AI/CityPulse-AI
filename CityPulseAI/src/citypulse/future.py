import argparse

import joblib
import numpy as np
import pandas as pd

from .features import build_features
from .forecast import calendar_base, levels_from_bundle


def forecast_future(history, bundle, hours, future_factors=None):
    if hours < 1:
        raise ValueError("Forecast horizon must be at least one hour.")
    history = history.copy()
    history["date_time"] = pd.to_datetime(history["date_time"])
    history = history.sort_values("date_time").reset_index(drop=True)
    if len(history) < 168 or history["traffic_volume"].isna().any():
        raise ValueError("At least 168 hourly observations with traffic values are required.")
    build_features(history)
    dates = pd.date_range(history["date_time"].iloc[-1] + pd.Timedelta(hours=1), periods=hours, freq="h")
    if future_factors is not None:
        future_factors = future_factors.copy()
        future_factors["date_time"] = pd.to_datetime(future_factors["date_time"])
        if not pd.DatetimeIndex(future_factors["date_time"]).equals(dates):
            raise ValueError("Future factors must contain exactly one ordered row per forecast hour.")
        required = ["temp", "rain_1h", "snow_1h", "clouds_all"]
        if any(column not in future_factors or future_factors[column].isna().any() for column in required):
            raise ValueError("Future factors must include complete temp, rain_1h, snow_1h and clouds_all columns.")
    results = []
    for index, date in enumerate(dates):
        previous = float(history["traffic_volume"].iloc[-1])
        row = history.iloc[-1].copy()
        row["date_time"] = date
        row["holiday"] = None
        if future_factors is not None:
            for column in ("temp", "rain_1h", "snow_1h", "clouds_all", "holiday"):
                if column in future_factors:
                    row[column] = future_factors.iloc[index][column]
        row["traffic_volume"] = 0.0
        history = pd.concat([history, row.to_frame().T], ignore_index=True)
        latest = build_features(history).iloc[[-1]]
        median, low, high = levels_from_bundle(bundle, latest, latest)
        median, low, high = float(median[0]), float(low[0]), float(high[0])
        base_row = calendar_base(bundle, latest)
        if base_row is not None:
            weight = 0.85 ** index
            median = float(base_row[0]) + (median - float(base_row[0])) * weight
        factor = float(bundle.get("interval_scale", 1.0)) * float(np.sqrt(index + 1))
        low = max(0.0, median - (median - min(low, high, median)) * factor)
        high = median + (max(low, high, median) - median) * factor
        history.loc[history.index[-1], "traffic_volume"] = median
        change = median - previous
        tolerance = max(abs(previous) * 0.02, 1.0)
        results.append({"date_time": date, "predicted_traffic": round(median, 1),
                        "predicted_trend": "increasing" if change > tolerance else "decreasing" if change < -tolerance else "stable",
                        "ci_low_90": round(min(low, high, median), 1),
                        "ci_high_90": round(max(low, high, median), 1),
                        "actual_traffic": np.nan, "status": "Not evaluated"})
    return pd.DataFrame(results)


def main():
    parser = argparse.ArgumentParser(description="Forecast future hourly traffic recursively.")
    parser.add_argument("--history", required=True)
    parser.add_argument("--bundle", default="artifacts/model_bundle.joblib")
    parser.add_argument("--hours", type=int, default=24)
    parser.add_argument("--future-factors", help="CSV with date_time and future weather columns")
    parser.add_argument("--output", default="reports/future_forecast.csv")
    args = parser.parse_args()
    factors = pd.read_csv(args.future_factors) if args.future_factors else None
    result = forecast_future(pd.read_csv(args.history), joblib.load(args.bundle), args.hours, factors)
    result.to_csv(args.output, index=False)
    print(f"Wrote {len(result)} forecasts to {args.output}")


if __name__ == "__main__":
    main()
