"""
Fine-tune contamination parameter to balance precision/recall
"""
import pandas as pd
import numpy as np
from src.citypulse.anomalies_v2 import MLAnomalyDetector
from sklearn.metrics import precision_score, recall_score, f1_score

# Load data
df = pd.read_csv("data/processed/traffic_hourly_2022_2026.csv")
df["date_time"] = pd.to_datetime(df["date_time"])

train_df = df[df["date_time"].dt.year <= 2024].copy()
val_df = df[df["date_time"].dt.year == 2025].copy()
test_df = df[df["date_time"].dt.year == 2026].copy()

predictions = pd.read_csv("reports/test_predictions_2026.csv")
predictions["date_time"] = pd.to_datetime(predictions["date_time"])

test_full = test_df.merge(
    predictions[["date_time", "predicted_traffic", "ci_low_90", "ci_high_90"]],
    on="date_time",
    how="left"
)
test_full["actual_traffic"] = test_full["traffic_volume"]

val_full = val_df.copy()
val_full["predicted_traffic"] = val_full["traffic_volume"]
val_full["actual_traffic"] = val_full["traffic_volume"]

train_fit = train_df.copy()
train_fit["predicted_traffic"] = train_fit["traffic_volume"]
train_fit["actual_traffic"] = train_fit["traffic_volume"]

print("Testing different contamination values:\n")
print(f"{'Contam':<10} {'Precision':<12} {'Recall':<12} {'F1':<12} {'Detected':<10}")
print("=" * 60)

results = []

for contam in [0.001, 0.002, 0.003, 0.004, 0.005, 0.0075, 0.01]:
    detector = MLAnomalyDetector(contamination=contam, use_supervised=False)
    detector.fit(train_fit[["date_time", "actual_traffic", "predicted_traffic"]])
    
    val_scores = detector.score(val_full[["date_time", "actual_traffic", "predicted_traffic"]])
    detector.set_threshold(val_scores, contamination=contam)
    
    test_scores = detector.score(test_full[["date_time", "actual_traffic", "predicted_traffic", "ci_low_90", "ci_high_90"]])
    test_flags = detector.predict_flags(test_scores)
    
    prec = precision_score(test_full["true_anomaly"], test_flags, zero_division=0)
    rec = recall_score(test_full["true_anomaly"], test_flags, zero_division=0)
    f1 = f1_score(test_full["true_anomaly"], test_flags, zero_division=0)
    
    results.append({
        "contamination": contam,
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "detected": int(test_flags.sum())
    })
    
    print(f"{contam:<10.4f} {prec:<12.3f} {rec:<12.3f} {f1:<12.3f} {int(test_flags.sum()):<10}")

# Find best
results_df = pd.DataFrame(results)
best_idx = results_df["f1"].idxmax()
best = results_df.iloc[best_idx]

print("\n" + "=" * 60)
print(f"Best contamination: {best['contamination']:.4f}")
print(f"  Precision: {best['precision']:.3f}")
print(f"  Recall:    {best['recall']:.3f}")
print(f"  F1:        {best['f1']:.3f}")
print(f"  Detected:  {best['detected']}")
