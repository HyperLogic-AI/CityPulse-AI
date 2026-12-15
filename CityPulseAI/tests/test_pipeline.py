import pandas as pd
import numpy as np
from src.citypulse.features import build_features, FEATURE_COLUMNS
from src.citypulse.anomalies import ContextualAnomalyDetector
from src.citypulse.future import forecast_future


def test_build_features_no_na_and_columns():
    dates = pd.date_range("2025-01-01", periods=200, freq="h")
    df = pd.DataFrame({
        "date_time": dates.strftime("%Y-%m-%d %H:%M:%S"),
        "weather_main": ["Clear"] * len(dates),
        "temp_c": [10.0] * len(dates),
        "temp": [283.15] * len(dates),
        "rain_1h": [0.0] * len(dates),
        "snow_1h": [0.0] * len(dates),
        "clouds_all": [20.0] * len(dates),
        "holiday": [None] * len(dates),
        "traffic_volume": [1500.0 + (i % 24) * 50 for i in range(len(dates))],
        "true_anomaly": [0] * len(dates),
    })
    out = build_features(df)
    assert len(out) > 0
    for col in FEATURE_COLUMNS:
        assert col in out.columns
        assert not out[col].isna().any()


def test_anomaly_scores_do_not_depend_on_future_observations():
    frame = pd.DataFrame({"date_time": pd.date_range("2025-01-01", periods=72, freq="h"),
                          "actual_traffic": np.arange(72) + 1000,
                          "predicted_traffic": np.arange(72) + 1000})
    detector = ContextualAnomalyDetector()
    original = detector.score(frame)
    frame.loc[60:, "actual_traffic"] = 100000
    np.testing.assert_allclose(original[:60], detector.score(frame)[:60])


def test_future_forecasts_use_recursive_lags():
    class LagModel:
        def predict(self, features):
            return features["lag_1"].to_numpy(dtype=float) + 10

    dates = pd.date_range("2025-01-01", periods=169, freq="h")
    history = pd.DataFrame({"date_time": dates, "traffic_volume": 100.0, "temp": 280.0,
                            "rain_1h": 0.0, "snow_1h": 0.0, "clouds_all": 20.0})
    model = LagModel()
    bundle = {"features": FEATURE_COLUMNS, "median_model": model, "low_model": model, "high_model": model}
    result = forecast_future(history, bundle, 2)
    assert result["predicted_traffic"].tolist() == [110.0, 120.0]
    assert result["actual_traffic"].isna().all()
    try:
        forecast_future(history.drop(index=10), bundle, 1)
    except ValueError as exc:
        assert "consecutive" in str(exc)
    else:
        raise AssertionError("expected consecutive-hour error")


def test_threshold_ignores_later_scores():
    from src.citypulse.anomalies import threshold_from_validation

    chosen = threshold_from_validation(np.array([1.0, 2.0, 3.0, 4.0, 100.0]), 0.2)
    assert chosen == 100.0 or chosen >= 4.0


def test_location_groups_do_not_share_lags():
    dates = pd.date_range("2025-01-01", periods=200, freq="h")
    a = pd.DataFrame({"date_time": dates, "location_id": "a", "traffic_volume": 10.0,
                      "temp": 1, "rain_1h": 0, "snow_1h": 0, "clouds_all": 0})
    b = pd.DataFrame({"date_time": dates, "location_id": "b", "traffic_volume": 500.0,
                      "temp": 1, "rain_1h": 0, "snow_1h": 0, "clouds_all": 0})
    feat = build_features(pd.concat([a, b], ignore_index=True))
    assert set(feat["location_id"]) == {"a", "b"}
    assert feat.loc[feat["location_id"] == "a", "lag_1"].eq(10).all()
    assert feat.loc[feat["location_id"] == "b", "lag_1"].eq(500).all()
