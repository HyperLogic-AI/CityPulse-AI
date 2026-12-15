import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


class ContextualAnomalyDetector:
    def __init__(self, contamination: float = 0.003, threshold: float = 8.4, random_state: int = 42):
        self.contamination = contamination
        self.threshold = threshold
        self.random_state = random_state

    def score(self, eval_df: pd.DataFrame) -> np.ndarray:
        dt = pd.to_datetime(eval_df["date_time"])
        context_key = dt.dt.hour.astype(str) + "_" + (dt.dt.dayofweek >= 5).astype(int).astype(str)

        rolling_baseline = (
            eval_df.groupby(context_key)["actual_traffic"]
            .transform(lambda s: s.shift(1).expanding(min_periods=2).median())
            .fillna(eval_df["predicted_traffic"])
        )

        err_pred = eval_df["actual_traffic"] - eval_df["predicted_traffic"]
        err_base = eval_df["actual_traffic"] - rolling_baseline
        abs_err = np.abs(err_pred)

        scale = (
            abs_err.groupby(context_key)
            .transform(lambda s: s.shift(1).expanding(min_periods=3).median())
            .fillna(220.0)
            .clip(lower=110.0)
        )

        z_pred = abs_err / scale
        z_base = np.abs(err_base) / scale
        aligned_direction = ((err_pred * err_base) > 0).astype(float)

        contextual_z = np.where(
            aligned_direction > 0,
            0.7 * np.minimum(z_pred, z_base) + 0.3 * np.maximum(z_pred, z_base),
            0.35 * np.minimum(z_pred, z_base),
        )

        prev_val = eval_df["actual_traffic"].shift(1).fillna(eval_df["actual_traffic"])
        local_jump = np.abs(eval_df["actual_traffic"] - prev_val) / scale
        return contextual_z + 0.4 * local_jump

    def predict_flags(self, scores: np.ndarray) -> np.ndarray:
        return (scores >= self.threshold).astype(int)


def threshold_from_validation(scores: np.ndarray, contamination: float = 0.003) -> float:
    """High quantile of out-of-sample scores. Does not look at the test year or labels."""
    if len(scores) == 0:
        raise ValueError("Validation scores are empty.")
    quantile = min(max(1.0 - float(contamination), 0.0), 1.0)
    return round(float(np.quantile(np.asarray(scores, dtype=float), quantile)), 4)


def compute_anomaly_metrics(y_true: np.ndarray, scores: np.ndarray, pred_flags: np.ndarray, threshold: float) -> dict:
    return {
        "method": "Causal contextual residual and previous-hour jump",
        "threshold": float(threshold),
        "true_anomalies_in_test": int(np.sum(y_true)),
        "detected_unusual_in_test": int(np.sum(pred_flags)),
        "Precision": round(float(precision_score(y_true, pred_flags, zero_division=0)), 3),
        "Recall": round(float(recall_score(y_true, pred_flags, zero_division=0)), 3),
        "F1_Score": round(float(f1_score(y_true, pred_flags, zero_division=0)), 3),
        "ROC_AUC": round(float(roc_auc_score(y_true, scores)), 4) if len(np.unique(y_true)) > 1 else None,
        "PR_AUC": round(float(average_precision_score(y_true, scores)), 4) if np.any(y_true) else None,
    }
