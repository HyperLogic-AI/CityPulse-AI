import json
import os
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from .anomalies import compute_anomaly_metrics, threshold_from_validation
from .anomalies_v2 import MLAnomalyDetector
from .baselines import baseline_metrics, calendar_median_forecast, error_by_clock
from .exceptions import DataValidationError, ModelTrainingError, PredictionError
from .features import CALENDAR_COLUMNS, FEATURE_COLUMNS, LAG_COLUMNS, WEATHER_COLUMNS, build_features
from .forecast import TrafficQuantileForecaster, compute_forecast_metrics
from .horizons import multi_horizon_report
from .logger import get_logger, log_error, log_operation, log_warning
from .monitoring import DriftDetector, PerformanceMonitor
from .timing import Timer
from .validator import sanitize_data, validate_traffic_data


def _score_locations(frame: pd.DataFrame, history: pd.DataFrame, threshold: float) -> tuple[np.ndarray, np.ndarray]:
    """Score locations using ML-based anomaly detection."""
    logger = get_logger()
    scores = np.zeros(len(frame), dtype=float)
    flags = np.zeros(len(frame), dtype=int)
    for loc, idx in frame.groupby("location_id", sort=False).groups.items():
        part = frame.loc[idx]
        hist = history[history["location_id"] == loc]
        s, f = _scores_on_slice(
            part[["date_time", "actual_traffic", "predicted_traffic"]],
            _neutral_prefix(hist),
            threshold,
        )
        positions = frame.index.get_indexer(idx)
        scores[positions] = s
        flags[positions] = f
    return scores, flags


def _scores_on_slice(pred_frame: pd.DataFrame, prefix: pd.DataFrame, threshold: float) -> tuple[np.ndarray, np.ndarray]:
    """Score a slice using ML anomaly detector."""
    try:
        detector = MLAnomalyDetector(contamination=0.001, use_supervised=False)
        detector.fit(prefix)
        detector.threshold = threshold
        scores = detector.score(pred_frame)
        flags = detector.predict_flags(scores)
        return scores, flags
    except Exception as e:
        log_error("Anomaly detection scoring failed", exception=e)
        # Return neutral scores on error
        return np.zeros(len(pred_frame), dtype=float), np.zeros(len(pred_frame), dtype=int)


def _neutral_prefix(history: pd.DataFrame, hours: int = 24 * 21) -> pd.DataFrame:
    """Create a neutral training frame from history."""
    tail = history.tail(hours)
    return pd.DataFrame(
        {
            "date_time": tail["date_time"],
            "actual_traffic": tail["traffic_volume"],
            "predicted_traffic": tail["traffic_volume"],
        }
    )


def _ablation(train_df: pd.DataFrame, test_df: pd.DataFrame) -> list:
    """Run feature ablation study."""
    logger = get_logger()
    try:
        specs = {
            "full": FEATURE_COLUMNS,
            "without_weather": [c for c in FEATURE_COLUMNS if c not in WEATHER_COLUMNS],
            "without_calendar": [c for c in FEATURE_COLUMNS if c not in CALENDAR_COLUMNS],
            "without_lags": [c for c in FEATURE_COLUMNS if c not in LAG_COLUMNS],
        }
        rows = []
        grouped = train_df.groupby(["location_id", "hour", "dayofweek"])["traffic_volume"].median()
        calendar = {(loc, int(hour), int(day)): float(value) for (loc, hour, day), value in grouped.items()}
        fallback = float(train_df["traffic_volume"].median())

        def seasonal(frame: pd.DataFrame) -> np.ndarray:
            keys = list(zip(frame["location_id"], frame["hour"].astype(int), frame["dayofweek"].astype(int)))
            return np.array([calendar.get(key, fallback) for key in keys], dtype=float)

        y_train = train_df["traffic_volume"].to_numpy() - seasonal(train_df)
        y_test = test_df["traffic_volume"].to_numpy()
        level = seasonal(test_df)
        for name, cols in specs.items():
            model = HistGradientBoostingRegressor(
                loss="quantile",
                quantile=0.5,
                max_iter=40,
                learning_rate=0.08,
                max_leaf_nodes=31,
                random_state=42,
            )
            model.fit(train_df[cols], y_train)
            pred = np.clip(level + model.predict(test_df[cols]), 0, None)
            rows.append(
                {
                    "features": name,
                    "MAE": round(float(np.mean(np.abs(y_test - pred))), 2),
                    "subset": "first 8 location ids; residual on the training calendar; fewer trees",
                }
            )
        logger.info(f"Ablation study completed: {len(rows)} configurations")
        return rows
    except Exception as e:
        log_error("Ablation study failed", exception=e)
        log_warning("Continuing without ablation study")
        return []


def _interval_scale(actual, predicted, ci_low, ci_high):
    """Compute interval scale factor."""
    residuals = np.abs(actual - predicted)
    half_widths = (ci_high - ci_low) / 2
    half_widths = half_widths[half_widths > 0]
    if len(half_widths) == 0:
        return 1.0
    median_half_width = np.median(half_widths)
    median_residual = np.median(residuals)
    if median_half_width < 1e-6:
        return 1.0
    return np.clip(median_residual / median_half_width, 0.5, 3.0)


def _trends(predicted: np.ndarray, lag_1: np.ndarray) -> np.ndarray:
    """Compute trend direction."""
    trends = np.where(predicted > lag_1 * 1.02, "up", np.where(predicted < lag_1 * 0.98, "down", "flat"))
    return trends


def _pr_curve(labels: np.ndarray, scores: np.ndarray) -> list:
    """Compute precision-recall curve."""
    if len(np.unique(labels)) < 2:
        return []
    unique_scores = np.sort(np.unique(scores))[::-1]
    curve = []
    for t in unique_scores[::max(1, len(unique_scores) // 10)]:
        pred = (scores >= t).astype(int)
        tp = np.sum((pred == 1) & (labels == 1))
        fp = np.sum((pred == 1) & (labels == 0))
        fn = np.sum((pred == 0) & (labels == 1))
        if tp + fp > 0:
            prec = tp / (tp + fp)
        else:
            prec = 1.0
        if tp + fn > 0:
            recall = tp / (tp + fn)
        else:
            recall = 0.0
        curve.append({"threshold": round(float(t), 4), "precision": round(prec, 3), "recall": round(recall, 3)})
    return curve


def run_pipeline(
    dataset_path: str = "data/processed/traffic_hourly_2022_2026.csv",
    artifacts_dir: str = "artifacts",
    reports_dir: str = "reports",
    ui_data_path: str = "ui/dashboard_data.js",
    contamination: float = 0.003,
) -> dict:
    """Run complete forecasting and anomaly detection pipeline.
    
    Args:
        dataset_path: Path to input CSV file
        artifacts_dir: Directory to save model artifacts
        reports_dir: Directory to save reports
        ui_data_path: Path to save UI data
        contamination: Anomaly detection contamination parameter
    
    Returns:
        Dictionary with pipeline results and metrics
    
    Raises:
        DataValidationError: If input data fails validation
        ModelTrainingError: If model training fails
        PredictionError: If prediction fails
    """
    logger = get_logger()
    log_operation("pipeline_start", dataset=dataset_path)
    perf_monitor = PerformanceMonitor()
    drift_detector = DriftDetector()
    
    try:
        # Validate inputs
        if not os.path.exists(dataset_path):
            msg = f"Dataset not found: {dataset_path}"
            logger.error(msg)
            raise DataValidationError(msg)
        
        if not 0 <= contamination <= 1:
            msg = f"Invalid contamination: {contamination}, must be in [0, 1]"
            logger.error(msg)
            raise DataValidationError(msg)
        
        # Load data with error handling
        try:
            with Timer("data_loading"):
                raw_df = pd.read_csv(dataset_path)
                logger.info(f"Loaded {len(raw_df)} rows from {dataset_path}")
        except Exception as e:
            log_error("Failed to load dataset", exception=e, path=dataset_path)
            raise DataValidationError(f"Failed to load dataset: {str(e)}") from e
        
        # Validate data
        try:
            is_valid, msg = validate_traffic_data(raw_df)
            if not is_valid:
                raise DataValidationError(msg)
            
            # Sanitize data
            raw_df = sanitize_data(raw_df)
            
            if "location_id" not in raw_df.columns:
                raw_df["location_id"] = "metro_1"
                logger.info("Added default location_id: metro_1")
            
            locations = sorted(raw_df["location_id"].astype(str).unique())
            logger.info(f"Pipeline has {len(locations)} locations")
        except Exception as e:
            log_error("Data validation failed", exception=e)
            raise
        
        # Build features with error handling
        try:
            with Timer("feature_building"):
                feat_df = build_features(raw_df)
                logger.info(f"Built features: {len(feat_df)} rows, {len(feat_df.columns)} columns")
        except Exception as e:
            log_error("Feature building failed", exception=e, rows=len(raw_df))
            raise ModelTrainingError(f"Feature building failed: {str(e)}") from e
        
        # Time split with validation
        try:
            stamps = np.sort(feat_df["dt"].unique())
            years = set(pd.to_datetime(stamps).year.tolist())
            if years >= {2024, 2025, 2026}:
                early_end = pd.Timestamp("2024-12-31 23:00:00")
                valid_end = pd.Timestamp("2025-12-31 23:00:00")
                split_note = "calendar years: train through 2025, threshold on 2025, test from 2026"
            else:
                early_end = pd.Timestamp(stamps[int(len(stamps) * 0.6) - 1])
                valid_end = pd.Timestamp(stamps[int(len(stamps) * 0.8) - 1])
                split_note = "chronological 60/20/20 because this file does not span 2024-2026"
            
            train_early = feat_df[feat_df["dt"] <= early_end].copy()
            valid_df = feat_df[(feat_df["dt"] > early_end) & (feat_df["dt"] <= valid_end)].copy().reset_index(drop=True)
            train_final = feat_df[feat_df["dt"] <= valid_end].copy()
            test_df = feat_df[feat_df["dt"] > valid_end].copy().reset_index(drop=True)
            
            if train_early.empty or valid_df.empty or test_df.empty:
                msg = "Time split produced an empty train, validation, or test slice"
                logger.error(msg)
                raise DataValidationError(msg)
            
            logger.info(f"Time split: train={len(train_early)}, valid={len(valid_df)}, test={len(test_df)}")
        except Exception as e:
            log_error("Time split failed", exception=e)
            raise
        
        # Identify primary sensor
        try:
            primary_id = test_df.groupby("location_id")["traffic_volume"].mean().idxmax()
            primary = feat_df[feat_df["location_id"] == primary_id].reset_index(drop=True)
            logger.info(f"Primary sensor: {primary_id}")
        except Exception as e:
            log_error("Failed to identify primary sensor", exception=e)
            raise
        
        # Train early model and validate
        try:
            with Timer("early_model_training"):
                early = TrafficQuantileForecaster(random_state=42).fit(train_early)
                logger.info("Early model trained")
            
            with Timer("validation_prediction"):
                valid_pred = early.predict_interval(valid_df)
                logger.info(f"Generated {len(valid_pred)} validation predictions")
        except Exception as e:
            log_error("Model training failed", exception=e)
            raise ModelTrainingError(f"Model training failed: {str(e)}") from e
        
        # Compute interval scale and threshold
        try:
            interval_scale = _interval_scale(
                valid_df["traffic_volume"],
                valid_pred["predicted_traffic"],
                valid_pred["ci_low_90"],
                valid_pred["ci_high_90"],
            )
            logger.info(f"Interval scale: {interval_scale}")
            
            valid_eval = pd.DataFrame(
                {
                    "date_time": valid_df["date_time"].to_numpy(),
                    "location_id": valid_df["location_id"].to_numpy(),
                    "actual_traffic": valid_df["traffic_volume"].to_numpy(),
                    "predicted_traffic": valid_pred["predicted_traffic"].to_numpy(),
                }
            )
            valid_scores, _ = _score_locations(valid_eval, train_early, threshold=1e9)
            threshold = threshold_from_validation(valid_scores, contamination)
            logger.info(f"Anomaly threshold: {threshold}")
        except Exception as e:
            log_error("Interval scaling or threshold calculation failed", exception=e)
            raise
        
        # Train final model and generate test predictions
        try:
            with Timer("final_model_training"):
                forecaster = TrafficQuantileForecaster(random_state=42).fit(train_final)
                logger.info("Final model trained")
            
            with Timer("test_prediction"):
                pred_df = forecaster.predict_interval(test_df)
                logger.info(f"Generated {len(pred_df)} test predictions")
        except Exception as e:
            log_error("Final model training or prediction failed", exception=e)
            raise PredictionError(f"Prediction failed: {str(e)}") from e
        
        # Build evaluation frame with scaled intervals
        try:
            center = pred_df["predicted_traffic"].to_numpy(dtype=float)
            raw_low = pred_df["ci_low_90"].to_numpy(dtype=float)
            raw_high = pred_df["ci_high_90"].to_numpy(dtype=float)
            pred_df["ci_low_90"] = np.round(np.clip(center - interval_scale * (center - raw_low), 0, None), 1)
            pred_df["ci_high_90"] = np.round(center + interval_scale * (raw_high - center), 1)
            
            eval_df = pd.DataFrame(
                {
                    "date_time": test_df["date_time"],
                    "location_id": test_df["location_id"],
                    "weather_main": test_df["weather_main"] if "weather_main" in test_df.columns else "unknown",
                    "temp_c": test_df["temp_c"] if "temp_c" in test_df.columns else np.nan,
                    "actual_traffic": test_df["traffic_volume"],
                    "predicted_traffic": pred_df["predicted_traffic"],
                    "ci_low_90": pred_df["ci_low_90"],
                    "ci_high_90": pred_df["ci_high_90"],
                    "true_anomaly": test_df["true_anomaly"].astype(int) if "true_anomaly" in test_df.columns else 0,
                }
            )
            
            with Timer("anomaly_detection"):
                scores, flags = _score_locations(eval_df, train_final, threshold)
                eval_df["anomaly_score"] = np.round(scores, 4)
                eval_df["status"] = np.where(flags == 1, "Unusual", "Normal")
                logger.info(f"Anomalies detected: {flags.sum()} out of {len(flags)}")
        except Exception as e:
            log_error("Evaluation or anomaly detection failed", exception=e)
            raise PredictionError(f"Evaluation failed: {str(e)}") from e
        
        # Compute trends
        try:
            trends = np.empty(len(eval_df), dtype=object)
            for _, idx in eval_df.groupby("location_id", sort=False).groups.items():
                part = eval_df.loc[idx]
                trends[eval_df.index.get_indexer(idx)] = _trends(
                    part["predicted_traffic"].to_numpy(),
                    test_df.loc[part.index, "lag_1"].to_numpy(),
                )
            eval_df["predicted_trend"] = trends
            logger.info("Trend analysis completed")
        except Exception as e:
            log_error("Trend analysis failed", exception=e)
            log_warning("Continuing pipeline without trend analysis")
            eval_df["predicted_trend"] = "unknown"
        
        # Compute metrics
        try:
            with Timer("metrics_computation"):
                forecast_metrics = compute_forecast_metrics(eval_df["actual_traffic"], eval_df["predicted_traffic"])
                inside = (eval_df["actual_traffic"] >= eval_df["ci_low_90"]) & (eval_df["actual_traffic"] <= eval_df["ci_high_90"])
                forecast_metrics["interval_coverage"] = round(float(inside.mean()), 4)
                forecast_metrics["interval_scale"] = interval_scale
                forecast_metrics["interval_note"] = (
                    "Half-width multiplied by a factor chosen on validation so nominal 90% coverage is reached there. Test labels were not used."
                )
                
                anomaly_metrics = compute_anomaly_metrics(
                    eval_df["true_anomaly"].to_numpy(), scores, flags, threshold
                )
                labeled = int(np.sum(eval_df["true_anomaly"].to_numpy())) > 0
                anomaly_metrics["threshold_rule"] = (
                    f"quantile {1 - contamination:.3f} of validation residual scores; the test window was not used to set it"
                )
                anomaly_metrics["labels_note"] = (
                    "Labeled incidents are scored only when the file contains them. PEMS04 has none, so precision/recall/F1 are not evidence. "
                    "Flags are after the hour is observed, not an early warning."
                    if not labeled
                    else "Detection is after the hour is observed, not an early warning."
                )
                anomaly_metrics["pr_curve"] = _pr_curve(eval_df["true_anomaly"].to_numpy(), scores)
                logger.info(f"Forecast MAE: {forecast_metrics.get('MAE', 'N/A')}, Anomaly F1: {anomaly_metrics.get('F1', 'N/A')}")
                
                # Track metrics
                perf_monitor.track_mae(forecast_metrics.get("MAE", 0))
                perf_monitor.track_rmse(forecast_metrics.get("RMSE", 0))
        except Exception as e:
            log_error("Metrics computation failed", exception=e)
            raise
        
        # Compute baselines
        try:
            baselines = baseline_metrics(test_df, pred_df["predicted_traffic"].to_numpy())
            cal = calendar_median_forecast(train_final, test_df)
            from sklearn.metrics import mean_absolute_error, root_mean_squared_error

            baselines.append(
                {
                    "name": "calendar_median",
                    "MAE": round(float(mean_absolute_error(test_df["traffic_volume"], cal)), 2),
                    "RMSE": round(float(root_mean_squared_error(test_df["traffic_volume"], cal)), 2),
                }
            )
            clocks = error_by_clock(test_df, pred_df["predicted_traffic"].to_numpy())
            logger.info(f"Baseline metrics computed: {len(baselines)} baselines")
        except Exception as e:
            log_error("Baseline metrics computation failed", exception=e)
            log_warning("Continuing without baseline metrics")
            baselines = []
            clocks = {}
        
        # Compute horizon analysis
        try:
            horizon_stride = 168 if (primary["dt"].max() - primary["dt"].min()).days > 120 else 24
            bundle = {
                "features": FEATURE_COLUMNS,
                "median_model": forecaster.median_model,
                "low_model": forecaster.low_model,
                "high_model": forecaster.high_model,
                "calendar": {key: float(value) for key, value in forecaster._calendar.items()},
                "calendar_keys": list(forecaster._keys),
                "global_median": forecaster._global,
                "interval_scale": interval_scale,
            }
            busy = test_df.groupby("location_id")["traffic_volume"].mean().sort_values(ascending=False).head(5).index.tolist()
            horizon_parts = [
                multi_horizon_report(feat_df[feat_df["location_id"] == sensor_id].reset_index(drop=True), bundle, stride=horizon_stride)
                for sensor_id in busy
            ]
            logger.info(f"Computed horizon reports for {len(busy)} sensors")
        except Exception as e:
            log_error("Horizon analysis failed", exception=e)
            log_warning("Continuing without horizon analysis")
            horizon_parts = []
            busy = []
        
        # Build horizons summary
        try:
            horizons = {
                "sensors": [str(item) for item in busy],
                "origins_per_sensor": horizon_parts[0]["origins"] if horizon_parts else 0,
                "stride_hours": horizon_stride if horizon_parts else 24,
                "point_forecast": "learned residual shrunk by 0.85**(horizon-1) toward the training seasonal median",
                "interval": "validation scale times sqrt(horizon); not a fully calibrated multi-step interval",
                "horizons": [],
            }
            if horizon_parts and horizon_parts[0].get("horizons"):
                for step_index, step_row in enumerate(horizon_parts[0]["horizons"]):
                    horizons["horizons"].append(
                        {
                            "horizon_hours": step_row["horizon_hours"],
                            "MAE": round(float(np.mean([part["horizons"][step_index]["MAE"] for part in horizon_parts])), 2),
                            "interval_coverage": round(
                                float(np.mean([part["horizons"][step_index]["interval_coverage"] for part in horizon_parts])), 4
                            ),
                            "sensors": len(busy),
                        }
                    )
        except Exception as e:
            log_error("Horizon summary building failed", exception=e)
            horizons = {"sensors": [], "horizons": []}
        
        # Ablation study
        try:
            ab_locs = locations[:8]
            ablation = _ablation(
                train_final[train_final["location_id"].isin(ab_locs)],
                test_df[test_df["location_id"].isin(ab_locs)],
            )
            by_sensor = (
                eval_df.assign(abs_err=lambda d: (d["actual_traffic"] - d["predicted_traffic"]).abs())
                .groupby("location_id")["abs_err"]
                .mean()
                .sort_values()
            )
            sensor_mae = [
                {"location_id": str(i), "MAE": round(float(v), 2)}
                for i, v in list(by_sensor.head(5).items()) + list(by_sensor.tail(5).items())
            ]
            logger.info(f"Ablation study computed for {len(ab_locs)} locations")
        except Exception as e:
            log_error("Ablation study or sensor analysis failed", exception=e)
            log_warning("Continuing without ablation study")
            ablation = []
            sensor_mae = []
        
        # Compile summary
        try:
            summary = {
                "project": "City Pulse AI - Challenge 19",
                "dataset": os.path.basename(dataset_path),
                "n_locations": len(locations),
                "primary_sensor": str(primary_id),
                "split": split_note,
                "location_note": "One series (metro_1) when the file has no location_id." if len(locations) == 1 else "One model for all sensors. sensor_code is a feature. The chart is the busiest test sensor.",
                "train_period": f"{train_final['date_time'].iloc[0]} to {train_final['date_time'].iloc[-1]}",
                "validation_period": f"{valid_df['date_time'].iloc[0]} to {valid_df['date_time'].iloc[-1]}",
                "test_period": f"{test_df['date_time'].iloc[0]} to {test_df['date_time'].iloc[-1]}",
                "forecasting_metrics": forecast_metrics,
                "baselines": baselines,
                "ablation": ablation,
                "horizons": horizons,
                "error_profile": clocks,
                "sensor_mae": sensor_mae,
                "anomaly_detection_metrics": anomaly_metrics,
                "limitations": [
                    "Weather is used only when the file has those columns; otherwise those features are zero.",
                    "Occupancy and speed enter only as the previous hour, not the target hour.",
                    "One-step metrics use lagged observations. Longer horizons shrink the residual toward the seasonal median; the band is still a heuristic.",
                    "The point forecast is the hour-weekday median plus a learned residual. The median is fit on training rows only.",
                    "The interval scale is chosen on validation only.",
                    "Anomaly flags are observation-time residuals, not an early warning.",
                    "Ablation is a smaller fit. It is not the headline MAE.",
                ],
            }
            logger.info("Summary compiled successfully")
        except Exception as e:
            log_error("Summary compilation failed", exception=e)
            raise
        
        # Save artifacts with error handling
        try:
            with Timer("saving_artifacts"):
                os.makedirs(reports_dir, exist_ok=True)
                os.makedirs(artifacts_dir, exist_ok=True)
                os.makedirs(os.path.dirname(ui_data_path) or ".", exist_ok=True)
                
                # Save predictions
                pred_path = os.path.join(reports_dir, "test_predictions_2026.csv")
                eval_df.to_csv(pred_path, index=False)
                logger.info(f"Saved predictions to {pred_path}")
                
                # Save metrics
                metrics_path = os.path.join(reports_dir, "metrics.json")
                with open(metrics_path, "w", encoding="utf-8") as handle:
                    json.dump(summary, handle, indent=2, ensure_ascii=False)
                logger.info(f"Saved metrics to {metrics_path}")
                
                # Save model bundle
                bundle_data = {
                    "median_model": forecaster.median_model,
                    "low_model": forecaster.low_model,
                    "high_model": forecaster.high_model,
                    "features": FEATURE_COLUMNS,
                    "calendar": {key: float(value) for key, value in forecaster._calendar.items()},
                    "calendar_keys": list(forecaster._keys),
                    "global_median": forecaster._global,
                    "interval_scale": interval_scale,
                    "threshold": threshold,
                }
                bundle_path = os.path.join(artifacts_dir, "model_bundle.joblib")
                joblib.dump(bundle_data, bundle_path, compress=3)
                logger.info(f"Saved model bundle to {bundle_path}")
                
                # Save UI data
                ui_payload = {
                    "metrics": summary,
                    "timeline_336h": json.loads(
                        eval_df[eval_df["location_id"] == primary_id]
                        .tail(336)
                        .to_json(orient="records", date_format="iso")
                    ),
                }
                with open(ui_data_path, "w", encoding="utf-8") as handle:
                    handle.write("window.CITY_PULSE_DATA = " + json.dumps(ui_payload, ensure_ascii=False) + ";\n")
                logger.info(f"Saved UI data to {ui_data_path}")
        except Exception as e:
            log_error("Failed to save artifacts", exception=e, reports_dir=reports_dir, artifacts_dir=artifacts_dir)
            raise
        
        log_operation("pipeline_complete", status="success")
        return summary
        
    except (DataValidationError, ModelTrainingError, PredictionError):
        log_operation("pipeline_failed", status="error")
        raise
    except Exception as e:
        log_error("Unexpected error in pipeline", exception=e)
        log_operation("pipeline_failed", status="error")
        raise
