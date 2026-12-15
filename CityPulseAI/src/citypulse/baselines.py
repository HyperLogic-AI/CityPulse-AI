import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, root_mean_squared_error


def _pack(name, actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    return {
        "name": name,
        "MAE": round(float(mean_absolute_error(actual, predicted)), 2),
        "RMSE": round(float(root_mean_squared_error(actual, predicted)), 2),
    }


def baseline_metrics(test_df: pd.DataFrame, model_pred: np.ndarray) -> list:
    actual = test_df["traffic_volume"].to_numpy(dtype=float)
    rows = [_pack("quantile_model", actual, model_pred)]
    rows.append(_pack("lag_1", actual, test_df["lag_1"]))
    rows.append(_pack("lag_24", actual, test_df["lag_24"]))
    rows.append(_pack("lag_168", actual, test_df["lag_168"]))
    return rows


def calendar_median_forecast(train_df: pd.DataFrame, test_df: pd.DataFrame) -> np.ndarray:
    keys_cols = ["location_id", "hour", "dayofweek"] if "location_id" in train_df.columns else ["hour", "dayofweek"]
    table = train_df.groupby(keys_cols)["traffic_volume"].median()
    global_median = float(train_df["traffic_volume"].median())
    if "location_id" in test_df.columns and "location_id" in keys_cols:
        keys = list(zip(test_df["location_id"].to_numpy(), test_df["hour"].to_numpy(), test_df["dayofweek"].to_numpy()))
    else:
        keys = list(zip(test_df["hour"].to_numpy(), test_df["dayofweek"].to_numpy()))
    return np.array([float(table[k]) if k in table.index else global_median for k in keys])


def error_by_clock(test_df: pd.DataFrame, predicted: np.ndarray) -> dict:
    frame = pd.DataFrame(
        {
            "hour": test_df["hour"].to_numpy(),
            "dayofweek": test_df["dayofweek"].to_numpy(),
            "abs_err": np.abs(test_df["traffic_volume"].to_numpy(dtype=float) - np.asarray(predicted, dtype=float)),
        }
    )
    by_hour = (
        frame.groupby("hour")["abs_err"].mean().reindex(range(24)).round(2).fillna(0).tolist()
    )
    by_dow = (
        frame.groupby("dayofweek")["abs_err"].mean().reindex(range(7)).round(2).fillna(0).tolist()
    )
    return {"mae_by_hour": by_hour, "mae_by_dow": by_dow}
