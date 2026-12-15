"""
Compare old vs new anomaly detection methods
"""
import pandas as pd
import numpy as np
from src.citypulse.anomalies import ContextualAnomalyDetector, threshold_from_validation
from src.citypulse.anomalies_v2 import MLAnomalyDetector, adaptive_threshold_from_validation
from sklearn.metrics import classification_report, confusion_matrix

# Load data
df = pd.read_csv("data/processed/traffic_hourly_2022_2026.csv")
df["date_time"] = pd.to_datetime(df["date_time"])

# Split data
train_df = df[df["date_time"].dt.year <= 2024].copy()
val_df = df[df["date_time"].dt.year == 2025].copy()
test_df = df[df["date_time"].dt.year == 2026].copy()

print(f"Train: {len(train_df)} rows")
print(f"Val:   {len(val_df)} rows")
print(f"Test:  {len(test_df)} rows")
print(f"Test anomalies: {test_df['true_anomaly'].sum()}")
print()

# Load predictions (we need predicted_traffic)
predictions = pd.read_csv("reports/test_predictions_2026.csv")
predictions["date_time"] = pd.to_datetime(predictions["date_time"])

# Merge test with predictions
test_full = test_df.merge(
    predictions[["date_time", "predicted_traffic", "ci_low_90", "ci_high_90"]],
    on="date_time",
    how="left"
)

# Prepare val data similarly (use simple prediction = actual for validation scoring)
val_full = val_df.copy()
val_full["predicted_traffic"] = val_full["traffic_volume"]
val_full["actual_traffic"] = val_full["traffic_volume"]

# Prepare test data
test_full["actual_traffic"] = test_full["traffic_volume"]

print("=" * 70)
print("METHOD 1: Original Contextual Detector")
print("=" * 70)

# Method 1: Original
detector1 = ContextualAnomalyDetector(contamination=0.003)

# Score validation
val_scores1 = detector1.score(val_full[["date_time", "actual_traffic", "predicted_traffic"]])
threshold1 = threshold_from_validation(val_scores1, contamination=0.003)
detector1.threshold = threshold1

# Score test
test_scores1 = detector1.score(test_full[["date_time", "actual_traffic", "predicted_traffic"]])
test_flags1 = detector1.predict_flags(test_scores1)

print(f"\nThreshold: {threshold1:.4f}")
print(f"Detected anomalies: {test_flags1.sum()}")
print(f"\nClassification Report:")
print(classification_report(
    test_full["true_anomaly"],
    test_flags1,
    target_names=["Normal", "Anomaly"],
    digits=3
))
print(f"\nConfusion Matrix:")
print(confusion_matrix(test_full["true_anomaly"], test_flags1))

print("\n" + "=" * 70)
print("METHOD 2: ML-based Detector (Unsupervised)")
print("=" * 70)

# Method 2: ML-based (unsupervised)
detector2 = MLAnomalyDetector(contamination=0.003, use_supervised=False)

# Fit on training data (use actual as predicted for fitting)
train_fit = train_df.copy()
train_fit["predicted_traffic"] = train_fit["traffic_volume"]
train_fit["actual_traffic"] = train_fit["traffic_volume"]
detector2.fit(train_fit[["date_time", "actual_traffic", "predicted_traffic"]])

# Score validation
val_scores2 = detector2.score(val_full[["date_time", "actual_traffic", "predicted_traffic"]])
threshold2 = adaptive_threshold_from_validation(val_scores2, contamination=0.003)
detector2.set_threshold(val_scores2, contamination=0.003)

# Score test
test_scores2 = detector2.score(test_full[["date_time", "actual_traffic", "predicted_traffic", "ci_low_90", "ci_high_90"]])
test_flags2 = detector2.predict_flags(test_scores2)

print(f"\nThreshold: {threshold2:.4f}")
print(f"Detected anomalies: {test_flags2.sum()}")
print(f"\nClassification Report:")
print(classification_report(
    test_full["true_anomaly"],
    test_flags2,
    target_names=["Normal", "Anomaly"],
    digits=3
))
print(f"\nConfusion Matrix:")
print(confusion_matrix(test_full["true_anomaly"], test_flags2))

print("\n" + "=" * 70)
print("METHOD 3: ML-based Detector (Semi-supervised)")
print("=" * 70)

# Method 3: ML-based with supervised component on validation
detector3 = MLAnomalyDetector(contamination=0.003, use_supervised=True)

# Fit on training data
detector3.fit(
    train_fit[["date_time", "actual_traffic", "predicted_traffic"]],
    train_labels=train_fit["true_anomaly"].values
)

# Score validation and optimize threshold
val_scores3 = detector3.score(val_full[["date_time", "actual_traffic", "predicted_traffic"]])
threshold3 = adaptive_threshold_from_validation(
    val_scores3,
    labels=val_full["true_anomaly"].values,
    optimize_f1=True
)
detector3.threshold = threshold3

# Score test
test_scores3 = detector3.score(test_full[["date_time", "actual_traffic", "predicted_traffic", "ci_low_90", "ci_high_90"]])
test_flags3 = detector3.predict_flags(test_scores3)

print(f"\nThreshold: {threshold3:.4f}")
print(f"Detected anomalies: {test_flags3.sum()}")
print(f"\nClassification Report:")
print(classification_report(
    test_full["true_anomaly"],
    test_flags3,
    target_names=["Normal", "Anomaly"],
    digits=3
))
print(f"\nConfusion Matrix:")
print(confusion_matrix(test_full["true_anomaly"], test_flags3))

print("\n" + "=" * 70)
print("SUMMARY COMPARISON")
print("=" * 70)

from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score

methods = [
    ("Original Contextual", test_flags1, test_scores1),
    ("ML Unsupervised", test_flags2, test_scores2),
    ("ML Semi-supervised", test_flags3, test_scores3),
]

results = []
for name, flags, scores in methods:
    results.append({
        "Method": name,
        "Precision": precision_score(test_full["true_anomaly"], flags, zero_division=0),
        "Recall": recall_score(test_full["true_anomaly"], flags, zero_division=0),
        "F1": f1_score(test_full["true_anomaly"], flags, zero_division=0),
        "ROC-AUC": roc_auc_score(test_full["true_anomaly"], scores),
        "Detected": int(flags.sum()),
    })

results_df = pd.DataFrame(results)
print("\n" + results_df.to_string(index=False))
print("\nBest F1 score:", results_df["F1"].max())
print("Best method:", results_df.loc[results_df["F1"].idxmax(), "Method"])
