import argparse
import json
import os
import joblib
import numpy as np
import pandas as pd
from .features import build_features
from .anomalies import ContextualAnomalyDetector
from .forecast import levels_from_bundle


def predict_from_trained_model(
    input_csv: str,
    bundle_path: str = "artifacts/model_bundle.joblib",
    output_csv: str = "reports/test_predictions_custom.csv",
    output_json: str = "reports/metrics_custom.json",
    threshold: float | None = None,
) -> dict:
    if not os.path.exists(bundle_path):
        raise FileNotFoundError(
            f"Trained model bundle not found at '{bundle_path}'. Run `python -m src.citypulse.pipeline` first."
        )

    bundle = joblib.load(bundle_path)
    features = bundle["features"]
    thr = float(threshold) if threshold is not None else float(bundle.get("threshold", 8.4))

    raw_df = pd.read_csv(input_csv)
    feat_df = build_features(raw_df)
    if feat_df.empty:
        raise ValueError("Not enough rows after feature engineering (need > 168 hourly rows).")

    med, lo, hi = levels_from_bundle(bundle, feat_df, feat_df)
    scale = float(bundle.get("interval_scale", 1.0))
    med = np.asarray(med, dtype=float)
    lo = np.minimum(np.asarray(lo, dtype=float), med)
    hi = np.maximum(np.asarray(hi, dtype=float), med)
    lo = np.clip(med - scale * (med - lo), 0, None)
    hi = med + scale * (hi - med)

    eval_df = pd.DataFrame(
        {
            "date_time": feat_df["date_time"],
            "weather_main": feat_df["weather_main"] if "weather_main" in feat_df.columns else "Clear",
            "temp_c": feat_df["temp_c"] if "temp_c" in feat_df.columns else 12.0,
            "actual_traffic": feat_df["traffic_volume"],
            "predicted_traffic": np.round(med, 1),
            "ci_low_90": np.round(np.minimum(lo, hi), 1),
            "ci_high_90": np.round(np.maximum(lo, hi), 1),
            "true_anomaly": feat_df["true_anomaly"].astype(int) if "true_anomaly" in feat_df.columns else 0,
        }
    )

    detector = ContextualAnomalyDetector(contamination=0.003, threshold=thr, random_state=42)
    scores = detector.score(eval_df)
    flags = detector.predict_flags(scores)

    eval_df["anomaly_score"] = np.round(scores, 4)
    eval_df["status"] = np.where(flags == 1, "Unusual", "Normal")

    actual = eval_df["actual_traffic"].to_numpy(dtype=float)
    pred = eval_df["predicted_traffic"].to_numpy(dtype=float)
    mae = round(float(np.mean(np.abs(actual - pred))), 2)
    rmse = round(float(np.sqrt(np.mean((actual - pred) ** 2))), 2)
    ss_res = float(np.sum((actual - pred) ** 2))
    ss_tot = float(np.sum((actual - np.mean(actual)) ** 2))
    r2 = round(float(1.0 - ss_res / ss_tot), 4) if ss_tot > 1e-9 else 0.0

    summary = {
        "project": "City Pulse AI - Trained Model Inference",
        "input_file": input_csv,
        "bundle_file": bundle_path,
        "rows_scored": int(len(eval_df)),
        "forecasting_metrics": {
            "MAE": mae,
            "RMSE": rmse,
            "R2": r2,
            "confidence_interval": "90% (5th-95th quantile band)",
        },
        "anomaly_detection_metrics": {
            "method": "Causal contextual residual and previous-hour jump",
            "threshold": thr,
            "detected_unusual_in_test": int(np.sum(flags)),
        },
    }

    os.makedirs(os.path.dirname(output_csv) or ".", exist_ok=True)
    os.makedirs(os.path.dirname(output_json) or ".", exist_ok=True)
    eval_df.to_csv(output_csv, index=False)
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    ui_payload = {
        "metrics": summary,
        "timeline_168h": eval_df.tail(168).to_dict(orient="records"),
    }
    ui_data_path = os.path.join("ui", "dashboard_data.js")
    with open(ui_data_path, "w", encoding="utf-8") as f:
        f.write("window.CITY_PULSE_DATA = " + json.dumps(ui_payload, ensure_ascii=False) + ";\n")

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run trained model bundle on a custom CSV input.")
    parser.add_argument("--input", required=True, help="Path to input CSV file")
    parser.add_argument("--bundle", default="artifacts/model_bundle.joblib", help="Path to trained model joblib")
    parser.add_argument("--out-csv", default="reports/test_predictions_custom.csv", help="Output CSV path")
    parser.add_argument("--out-json", default="reports/metrics_custom.json", help="Output JSON path")
    parser.add_argument("--threshold", type=float, default=None, help="Anomaly threshold")
    args = parser.parse_args()

    result = predict_from_trained_model(
        input_csv=args.input,
        bundle_path=args.bundle,
        output_csv=args.out_csv,
        output_json=args.out_json,
        threshold=args.threshold,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
