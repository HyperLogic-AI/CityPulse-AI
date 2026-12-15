"""
Performance monitoring and model drift detection for CityPulse AI
Tracks metrics, performance, and model degradation
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple
from datetime import datetime
from .logger import get_logger, log_metric
import json
from pathlib import Path


class PerformanceMonitor:
    """
    Monitor model performance and detect drift
    """
    
    def __init__(self, baseline_mae: float = 138.16, baseline_r2: float = 0.9777):
        """
        Initialize performance monitor
        
        Args:
            baseline_mae: Baseline MAE for drift detection
            baseline_r2: Baseline R² for drift detection
        """
        self.baseline_mae = baseline_mae
        self.baseline_r2 = baseline_r2
        self.history: List[Dict] = []
        self.logger = get_logger()
    
    def record_prediction(
        self,
        actual: np.ndarray,
        predicted: np.ndarray,
        timestamp: datetime = None
    ) -> Dict:
        """
        Record a prediction and compute metrics
        
        Args:
            actual: Actual values
            predicted: Predicted values
            timestamp: Timestamp of prediction
        
        Returns:
            Dictionary of computed metrics
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        # Compute metrics
        mae = np.mean(np.abs(actual - predicted))
        rmse = np.sqrt(np.mean((actual - predicted) ** 2))
        mape = np.mean(np.abs((actual - predicted) / (actual + 1))) * 100
        
        # Compute R²
        ss_res = np.sum((actual - predicted) ** 2)
        ss_tot = np.sum((actual - np.mean(actual)) ** 2)
        r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        
        # Detect drift
        mae_drift_pct = ((mae - self.baseline_mae) / self.baseline_mae) * 100
        r2_drift_pct = ((self.baseline_r2 - r2) / self.baseline_r2) * 100
        
        record = {
            "timestamp": timestamp.isoformat(),
            "mae": float(mae),
            "rmse": float(rmse),
            "mape": float(mape),
            "r2": float(r2),
            "mae_drift_pct": float(mae_drift_pct),
            "r2_drift_pct": float(r2_drift_pct),
            "sample_size": len(actual)
        }
        
        self.history.append(record)
        
        # Log metrics
        log_metric("mae", mae, baseline=self.baseline_mae)
        log_metric("r2", r2, baseline=self.baseline_r2)
        
        # Warn if drift detected
        if abs(mae_drift_pct) > 10:
            self.logger.warning(
                f"MAE drift detected: {mae:.2f} vs baseline {self.baseline_mae:.2f} "
                f"({mae_drift_pct:+.1f}%)"
            )
        
        if abs(r2_drift_pct) > 10:
            self.logger.warning(
                f"R² drift detected: {r2:.4f} vs baseline {self.baseline_r2:.4f} "
                f"({r2_drift_pct:+.1f}%)"
            )
        
        return record
    
    def get_summary(self) -> Dict:
        """
        Get summary of monitoring history
        
        Returns:
            Summary statistics
        """
        if not self.history:
            return {}
        
        metrics = ["mae", "rmse", "mape", "r2"]
        summary = {}
        
        for metric in metrics:
            values = [h[metric] for h in self.history]
            summary[metric] = {
                "current": values[-1],
                "mean": float(np.mean(values)),
                "min": float(np.min(values)),
                "max": float(np.max(values)),
                "std": float(np.std(values))
            }
        
        return summary
    
    def save_history(self, filepath: str = "monitoring_history.json"):
        """Save monitoring history to file"""
        with open(filepath, "w") as f:
            json.dump(self.history, f, indent=2)
        self.logger.info(f"Monitoring history saved to {filepath}")


class DriftDetector:
    """
    Detect data and model drift using statistical tests
    """
    
    def __init__(self, threshold: float = 0.05):
        """
        Initialize drift detector
        
        Args:
            threshold: p-value threshold for drift detection
        """
        self.threshold = threshold
        self.logger = get_logger()
    
    def detect_drift(
        self,
        reference: np.ndarray,
        current: np.ndarray,
        test_type: str = "ks"
    ) -> Tuple[bool, float]:
        """
        Detect data drift using statistical test
        
        Args:
            reference: Reference distribution (baseline)
            current: Current distribution (new data)
            test_type: "ks" for Kolmogorov-Smirnov, "ks" default
        
        Returns:
            Tuple of (drift_detected, p_value)
        """
        from scipy import stats
        
        if test_type == "ks":
            # Kolmogorov-Smirnov test
            statistic, p_value = stats.ks_2samp(reference, current)
        else:
            # Default to KS
            statistic, p_value = stats.ks_2samp(reference, current)
        
        drift_detected = p_value < self.threshold
        
        if drift_detected:
            self.logger.warning(
                f"Data drift detected (p-value={p_value:.4f} < {self.threshold})"
            )
        
        return drift_detected, float(p_value)
    
    def detect_distribution_shift(
        self,
        reference_df: pd.DataFrame,
        current_df: pd.DataFrame,
        columns: List[str] = None
    ) -> Dict[str, Tuple[bool, float]]:
        """
        Detect distribution shift in multiple columns
        
        Args:
            reference_df: Reference dataframe
            current_df: Current dataframe
            columns: Columns to check (all numeric if None)
        
        Returns:
            Dictionary mapping column name to (drift_detected, p_value)
        """
        if columns is None:
            columns = reference_df.select_dtypes(include=[np.number]).columns
        
        results = {}
        for col in columns:
            if col not in reference_df.columns or col not in current_df.columns:
                continue
            
            drift, p_val = self.detect_drift(
                reference_df[col].dropna().values,
                current_df[col].dropna().values
            )
            results[col] = (drift, p_val)
        
        return results
    
    def detect_outlier_drift(
        self,
        reference: np.ndarray,
        current: np.ndarray,
        percentile_threshold: float = 0.95
    ) -> Dict:
        """
        Detect shift in outlier distribution
        
        Args:
            reference: Reference data
            current: Current data
            percentile_threshold: Percentile threshold for outliers
        
        Returns:
            Dictionary with drift statistics
        """
        ref_threshold = np.percentile(reference, percentile_threshold * 100)
        current_threshold = np.percentile(current, percentile_threshold * 100)
        
        ref_outlier_ratio = (reference > ref_threshold).sum() / len(reference)
        current_outlier_ratio = (current > current_threshold).sum() / len(current)
        
        drift = abs(current_outlier_ratio - ref_outlier_ratio) > 0.05
        
        return {
            "drift": drift,
            "reference_outlier_ratio": float(ref_outlier_ratio),
            "current_outlier_ratio": float(current_outlier_ratio),
            "reference_threshold": float(ref_threshold),
            "current_threshold": float(current_threshold)
        }


class PerformanceTracker:
    """
    Track performance metrics over time
    """
    
    def __init__(self, window_size: int = 100):
        """
        Initialize performance tracker
        
        Args:
            window_size: Size of rolling window for analysis
        """
        self.window_size = window_size
        self.metrics = {
            "predictions": [],
            "actuals": [],
            "mae_window": [],
            "r2_window": []
        }
        self.logger = get_logger()
    
    def update(self, actual: float, predicted: float):
        """Update tracker with new prediction"""
        self.metrics["predictions"].append(predicted)
        self.metrics["actuals"].append(actual)
        
        # Update rolling window metrics
        if len(self.metrics["predictions"]) >= self.window_size:
            recent_pred = np.array(self.metrics["predictions"][-self.window_size:])
            recent_actual = np.array(self.metrics["actuals"][-self.window_size:])
            
            mae = np.mean(np.abs(recent_actual - recent_pred))
            ss_res = np.sum((recent_actual - recent_pred) ** 2)
            ss_tot = np.sum((recent_actual - np.mean(recent_actual)) ** 2)
            r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
            
            self.metrics["mae_window"].append(mae)
            self.metrics["r2_window"].append(r2)
    
    def get_trend(self, metric: str = "mae_window") -> str:
        """
        Get trend direction for a metric
        
        Returns:
            "improving", "degrading", or "stable"
        """
        if len(self.metrics[metric]) < 2:
            return "unknown"
        
        recent = self.metrics[metric][-10:]
        if len(recent) < 2:
            return "unknown"
        
        # Simple linear regression to determine trend
        x = np.arange(len(recent))
        y = np.array(recent)
        slope = np.polyfit(x, y, 1)[0]
        
        if abs(slope) < 0.001:
            return "stable"
        elif slope > 0:
            return "degrading" if "mae" in metric else "improving"
        else:
            return "improving" if "mae" in metric else "degrading"
