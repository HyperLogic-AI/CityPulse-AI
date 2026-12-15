"""
Enhanced Anomaly Detection with Machine Learning
Improves precision while maintaining high recall
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from .exceptions import ModelTrainingError, PredictionError
from .logger import get_logger, log_error
from .timing import Timer
from .validator import validate_dataframe


class MLAnomalyDetector:
    """
    Multi-method anomaly detector combining:
    1. Isolation Forest (unsupervised)
    2. Statistical residual analysis
    3. Pattern deviation scoring
    4. Optional: Supervised classifier if labels available
    """
    
    def __init__(
        self,
        contamination: float = 0.003,
        threshold: float = None,
        use_supervised: bool = False,
        random_state: int = 42
    ):
        self.contamination = contamination
        self.threshold = threshold
        self.use_supervised = use_supervised
        self.random_state = random_state
        self.scaler = StandardScaler()
        self.isolation_forest = IsolationForest(
            contamination=contamination,
            random_state=random_state,
            n_estimators=100
        )
        if use_supervised:
            self.supervised_model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=random_state,
                class_weight='balanced'
            )
        
    def _extract_anomaly_features(self, eval_df: pd.DataFrame) -> pd.DataFrame:
        """Extract rich features for anomaly detection"""
        dt = pd.to_datetime(eval_df["date_time"])
        
        # 1. Residual-based features
        err_pred = eval_df["actual_traffic"] - eval_df["predicted_traffic"]
        abs_err = np.abs(err_pred)
        rel_err = abs_err / (eval_df["predicted_traffic"] + 1)
        
        # 2. Context-aware baseline
        context_key = dt.dt.hour.astype(str) + "_" + (dt.dt.dayofweek >= 5).astype(int).astype(str)
        
        rolling_median = (
            eval_df.groupby(context_key)["actual_traffic"]
            .transform(lambda s: s.shift(1).expanding(min_periods=5).median())
            .fillna(eval_df["predicted_traffic"])
        )
        
        rolling_std = (
            eval_df.groupby(context_key)["actual_traffic"]
            .transform(lambda s: s.shift(1).expanding(min_periods=5).std())
            .fillna(220.0)
            .clip(lower=50.0)
        )
        
        err_baseline = eval_df["actual_traffic"] - rolling_median
        z_baseline = np.abs(err_baseline) / rolling_std
        
        # 3. Temporal change features
        prev_val = eval_df["actual_traffic"].shift(1).fillna(eval_df["actual_traffic"])
        local_change = eval_df["actual_traffic"] - prev_val
        local_change_pct = local_change / (prev_val + 1)
        
        # 4. Rolling statistics
        rolling_3h_mean = eval_df["actual_traffic"].rolling(3, min_periods=1).mean()
        rolling_3h_std = eval_df["actual_traffic"].rolling(3, min_periods=1).std().fillna(100)
        deviation_from_recent = (eval_df["actual_traffic"] - rolling_3h_mean) / (rolling_3h_std + 1)
        
        # 5. Prediction confidence features
        if "ci_low_90" in eval_df.columns and "ci_high_90" in eval_df.columns:
            interval_width = eval_df["ci_high_90"] - eval_df["ci_low_90"]
            outside_interval = (
                (eval_df["actual_traffic"] < eval_df["ci_low_90"]) |
                (eval_df["actual_traffic"] > eval_df["ci_high_90"])
            ).astype(float)
            distance_from_interval = np.maximum(
                0,
                np.maximum(
                    eval_df["ci_low_90"] - eval_df["actual_traffic"],
                    eval_df["actual_traffic"] - eval_df["ci_high_90"]
                )
            )
        else:
            interval_width = abs_err
            outside_interval = 0
            distance_from_interval = 0
        
        # 6. Time-based features
        hour = dt.dt.hour
        is_night = ((hour >= 22) | (hour <= 6)).astype(float)
        is_rush_hour = ((hour >= 7) & (hour <= 9) | (hour >= 17) & (hour <= 19)).astype(float)
        is_weekend = (dt.dt.dayofweek >= 5).astype(float)
        
        # 7. Weather-based features (if available)
        if "rain_1h" in eval_df.columns:
            has_rain = (eval_df["rain_1h"] > 0).astype(float)
            has_snow = (eval_df["snow_1h"] > 0).astype(float) if "snow_1h" in eval_df.columns else 0
        else:
            has_rain = 0
            has_snow = 0
        
        # Combine all features
        features = pd.DataFrame({
            # Residual features
            'abs_error': abs_err,
            'rel_error': rel_err,
            'z_baseline': z_baseline,
            'signed_error': err_pred,
            
            # Change features
            'local_change': local_change,
            'local_change_pct': local_change_pct,
            'deviation_from_recent': deviation_from_recent,
            
            # Confidence features
            'interval_width': interval_width,
            'outside_interval': outside_interval,
            'distance_from_interval': distance_from_interval,
            
            # Time features
            'hour': hour,
            'is_night': is_night,
            'is_rush_hour': is_rush_hour,
            'is_weekend': is_weekend,
            
            # Weather
            'has_rain': has_rain,
            'has_snow': has_snow,
            
            # Actual value features
            'traffic_level': eval_df["actual_traffic"],
            'predicted_traffic': eval_df["predicted_traffic"],
        })
        
        return features
    
    def fit(self, train_df: pd.DataFrame, train_labels: np.ndarray = None):
        """Fit the anomaly detector
        
        Args:
            train_df: DataFrame with actual_traffic, predicted_traffic, date_time
            train_labels: Optional anomaly labels for supervised learning
            
        Returns:
            Self for chaining
            
        Raises:
            ModelTrainingError: If fitting fails
        """
        logger = get_logger()
        try:
            with Timer("anomaly_detector_fit"):
                if train_df.empty:
                    raise ModelTrainingError("Training dataframe is empty")
                
                required_cols = {"actual_traffic", "predicted_traffic", "date_time"}
                if not required_cols.issubset(train_df.columns):
                    raise ModelTrainingError(f"Missing required columns: {required_cols - set(train_df.columns)}")
                
                features = self._extract_anomaly_features(train_df)
                if features.empty:
                    raise ModelTrainingError("Feature extraction resulted in empty dataframe")
                
                features_scaled = self.scaler.fit_transform(features)
                
                # Fit Isolation Forest
                self.isolation_forest.fit(features_scaled)
                logger.info(f"Fitted Isolation Forest on {len(train_df)} samples")
                
                # Fit supervised model if labels provided
                if self.use_supervised and train_labels is not None:
                    if len(train_labels) != len(train_df):
                        raise ModelTrainingError(f"Label length {len(train_labels)} != data length {len(train_df)}")
                    self.supervised_model.fit(features_scaled, train_labels)
                    self._fitted_supervised = True
                    logger.info(f"Fitted supervised model with {np.sum(train_labels)} positive labels")
                else:
                    self._fitted_supervised = False
                
                return self
        except Exception as e:
            log_error("Anomaly detector fit failed", exception=e, samples=len(train_df))
            raise ModelTrainingError(f"Detector fitting failed: {str(e)}") from e
    
    def score(self, eval_df: pd.DataFrame) -> np.ndarray:
        """Compute anomaly scores
        
        Args:
            eval_df: DataFrame with actual_traffic, predicted_traffic, date_time
            
        Returns:
            Array where higher values = more anomalous
            
        Raises:
            PredictionError: If scoring fails
        """
        logger = get_logger()
        try:
            with Timer("anomaly_scoring"):
                if eval_df.empty:
                    raise PredictionError("Evaluation dataframe is empty")
                
                required_cols = {"actual_traffic", "predicted_traffic", "date_time"}
                if not required_cols.issubset(eval_df.columns):
                    raise PredictionError(f"Missing required columns: {required_cols - set(eval_df.columns)}")
                
                features = self._extract_anomaly_features(eval_df)
                if features.empty:
                    raise PredictionError("Feature extraction resulted in empty dataframe")
                
                features_scaled = self.scaler.transform(features)
                
                # 1. Isolation Forest score (convert to positive, higher = more anomalous)
                iso_scores = -self.isolation_forest.score_samples(features_scaled)
                
                # 2. Statistical score (manual calculation for interpretability)
                stat_score = (
                    np.abs(features['z_baseline']) +
                    0.5 * np.abs(features['deviation_from_recent']) +
                    0.3 * features['outside_interval'] +
                    0.2 * np.abs(features['local_change_pct'])
                )
                
                # 3. Combine scores
                combined_score = 0.6 * iso_scores + 0.4 * stat_score
                
                # 4. Add supervised probability if available
                if self._fitted_supervised:
                    proba = self.supervised_model.predict_proba(features_scaled)
                    # Handle case where model only saw one class
                    if proba.shape[1] == 2:
                        supervised_proba = proba[:, 1]
                    else:
                        supervised_proba = proba[:, 0]  # only one class
                    combined_score = 0.5 * combined_score + 0.5 * supervised_proba * 10  # scale proba
                
                logger.info(f"Computed anomaly scores for {len(eval_df)} samples; mean={combined_score.mean():.3f}")
                return combined_score
        except Exception as e:
            log_error("Anomaly scoring failed", exception=e, samples=len(eval_df))
            raise PredictionError(f"Scoring failed: {str(e)}") from e
    
    def predict_flags(self, scores: np.ndarray) -> np.ndarray:
        """Convert scores to binary flags"""
        if self.threshold is None:
            raise ValueError("Threshold not set. Call set_threshold first.")
        return (scores >= self.threshold).astype(int)
    
    def set_threshold(self, validation_scores: np.ndarray, contamination: float = None):
        """Set threshold based on validation scores"""
        if contamination is None:
            contamination = self.contamination
        quantile = min(max(1.0 - float(contamination), 0.0), 1.0)
        self.threshold = float(np.quantile(validation_scores, quantile))
        return self.threshold


def adaptive_threshold_from_validation(
    scores: np.ndarray,
    labels: np.ndarray = None,
    contamination: float = 0.003,
    optimize_f1: bool = False
) -> float:
    """
    Advanced threshold selection:
    - If no labels: use quantile (unsupervised)
    - If labels available and optimize_f1: maximize F1 on validation
    - Otherwise: balance precision/recall
    """
    if labels is None or not optimize_f1:
        # Unsupervised: use quantile
        quantile = min(max(1.0 - float(contamination), 0.0), 1.0)
        return round(float(np.quantile(scores, quantile)), 4)
    
    # Supervised: find threshold that maximizes F1
    best_f1 = 0
    best_threshold = np.quantile(scores, 0.95)
    
    # Try multiple threshold candidates
    candidates = np.percentile(scores, [90, 92, 94, 95, 96, 97, 98, 99, 99.5])
    
    for threshold in candidates:
        preds = (scores >= threshold).astype(int)
        if np.sum(preds) == 0:
            continue
        f1 = f1_score(labels, preds, zero_division=0)
        if f1 > best_f1:
            best_f1 = f1
            best_threshold = threshold
    
    return round(float(best_threshold), 4)


def compute_anomaly_metrics(
    y_true: np.ndarray,
    scores: np.ndarray,
    pred_flags: np.ndarray,
    threshold: float,
    method_name: str = "ML-based multi-method detector"
) -> dict:
    """Compute comprehensive anomaly detection metrics
    
    Args:
        y_true: Ground truth labels
        scores: Anomaly scores
        pred_flags: Binary predictions
        threshold: Threshold used for predictions
        method_name: Name of detection method
        
    Returns:
        Dictionary with precision, recall, F1, ROC-AUC metrics
        
    Raises:
        PredictionError: If metric computation fails
    """
    logger = get_logger()
    try:
        with Timer("anomaly_metrics_computation"):
            if len(y_true) != len(scores) or len(y_true) != len(pred_flags):
                raise PredictionError("Mismatched array lengths")
            
            if len(y_true) == 0:
                raise PredictionError("Empty input arrays")
            
            metrics = {
                "method": method_name,
                "threshold": float(threshold),
                "true_anomalies_in_test": int(np.sum(y_true)),
                "detected_unusual_in_test": int(np.sum(pred_flags)),
                "Precision": round(float(precision_score(y_true, pred_flags, zero_division=0)), 3),
                "Recall": round(float(recall_score(y_true, pred_flags, zero_division=0)), 3),
                "F1_Score": round(float(f1_score(y_true, pred_flags, zero_division=0)), 3),
                "ROC_AUC": round(float(roc_auc_score(y_true, scores)), 4) if len(np.unique(y_true)) > 1 else None,
                "PR_AUC": round(float(average_precision_score(y_true, scores)), 4) if np.any(y_true) else None,
            }
            logger.info(f"Anomaly metrics: Precision={metrics['Precision']}, Recall={metrics['Recall']}, F1={metrics['F1_Score']}")
            return metrics
    except Exception as e:
        log_error("Anomaly metrics computation failed", exception=e, samples=len(y_true))
        raise PredictionError(f"Metrics computation failed: {str(e)}") from e
