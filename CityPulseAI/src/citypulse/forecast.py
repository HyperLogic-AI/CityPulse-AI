import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error

from .exceptions import ModelTrainingError, PredictionError
from .features import FEATURE_COLUMNS
from .logger import get_logger, log_error
from .timing import Timer


class TrafficQuantileForecaster:
    def __init__(self, random_state: int = 42):
        self.random_state = random_state
        self.median_model = HistGradientBoostingRegressor(
            loss="quantile",
            quantile=0.50,
            max_iter=40,
            learning_rate=0.06,
            max_leaf_nodes=63,
            random_state=random_state,
        )
        self.low_model = HistGradientBoostingRegressor(
            loss="quantile",
            quantile=0.05,
            max_iter=30,
            learning_rate=0.06,
            max_leaf_nodes=31,
            random_state=random_state,
        )
        self.high_model = HistGradientBoostingRegressor(
            loss="quantile",
            quantile=0.95,
            max_iter=30,
            learning_rate=0.06,
            max_leaf_nodes=31,
            random_state=random_state,
        )

    def fit(self, train_df: pd.DataFrame) -> "TrafficQuantileForecaster":
        """Fit forecasting models.
        
        Args:
            train_df: Training dataframe with traffic_volume and features
            
        Returns:
            Self for chaining
            
        Raises:
            ModelTrainingError: If training fails
        """
        logger = get_logger()
        try:
            with Timer("model_fitting"):
                if train_df.empty:
                    raise ModelTrainingError("Training dataframe is empty")
                
                self._keys = (
                    ["location_id", "hour", "dayofweek"]
                    if "location_id" in train_df.columns
                    else ["hour", "dayofweek"]
                )
                self._calendar = train_df.groupby(self._keys)["traffic_volume"].median()
                self._global = float(train_df["traffic_volume"].median())
                base = self._calendar_level(train_df)
                x_train = train_df[FEATURE_COLUMNS]
                
                if x_train.empty:
                    raise ModelTrainingError("Feature matrix is empty")
                
                residual = train_df["traffic_volume"].to_numpy(dtype=float) - base
                
                self.median_model.fit(x_train, residual)
                self.low_model.fit(x_train, residual)
                self.high_model.fit(x_train, residual)
                logger.info(f"Fitted models on {len(train_df)} samples")
                return self
        except Exception as e:
            log_error("Model fitting failed", exception=e, samples=len(train_df))
            raise ModelTrainingError(f"Model fitting failed: {str(e)}") from e

    def _calendar_level(self, df: pd.DataFrame) -> np.ndarray:
        """Compute seasonal level from calendar."""
        try:
            if "location_id" in self._keys:
                keys = list(
                    zip(
                        df["location_id"].to_numpy(),
                        df["hour"].to_numpy(),
                        df["dayofweek"].to_numpy(),
                    )
                )
            else:
                keys = list(zip(df["hour"].to_numpy(), df["dayofweek"].to_numpy()))
            return np.array(
                [float(self._calendar[k]) if k in self._calendar.index else self._global for k in keys]
            )
        except Exception as e:
            logger = get_logger()
            log_error("Calendar level computation failed", exception=e)
            raise PredictionError(f"Calendar level computation failed: {str(e)}") from e

    def predict_interval(self, df: pd.DataFrame) -> pd.DataFrame:
        """Generate predictions with 90% confidence intervals.
        
        Args:
            df: Dataframe with features
            
        Returns:
            DataFrame with predicted_traffic and confidence interval bounds
            
        Raises:
            PredictionError: If prediction fails
        """
        logger = get_logger()
        try:
            with Timer("prediction"):
                if df.empty:
                    raise PredictionError("Input dataframe is empty")
                
                base = self._calendar_level(df)
                x_val = df[FEATURE_COLUMNS]
                
                med = np.clip(base + self.median_model.predict(x_val), 0, None)
                lo = np.clip(base + self.low_model.predict(x_val), 0, None)
                hi = np.clip(base + self.high_model.predict(x_val), 0, None)
                
                result = pd.DataFrame(
                    {
                        "predicted_traffic": np.round(med, 1),
                        "ci_low_90": np.round(np.minimum(np.minimum(lo, hi), med), 1),
                        "ci_high_90": np.round(np.maximum(np.maximum(lo, hi), med), 1),
                    }
                )
                logger.info(f"Generated {len(result)} predictions")
                return result
        except Exception as e:
            log_error("Prediction generation failed", exception=e, samples=len(df))
            raise PredictionError(f"Prediction failed: {str(e)}") from e


def calendar_base(bundle: dict, calendar_rows: pd.DataFrame) -> np.ndarray | None:
    """Training-only seasonal level, or None when the bundle has no calendar.
    
    Args:
        bundle: Model bundle dictionary
        calendar_rows: Dataframe with hour/dayofweek columns
        
    Returns:
        Array of seasonal levels or None
        
    Raises:
        PredictionError: If computation fails
    """
    logger = get_logger()
    try:
        calendar = bundle.get("calendar")
        if not calendar:
            return None
        fallback = float(bundle.get("global_median", 0.0))
        has_location = "location_id" in calendar_rows.columns and bundle.get("calendar_keys") == [
            "location_id",
            "hour",
            "dayofweek",
        ]
        base = np.empty(len(calendar_rows), dtype=float)
        hours = calendar_rows["hour"].to_numpy()
        days = calendar_rows["dayofweek"].to_numpy()
        locations = calendar_rows["location_id"].to_numpy() if has_location else None
        for i in range(len(calendar_rows)):
            key = (locations[i], int(hours[i]), int(days[i])) if has_location else (int(hours[i]), int(days[i]))
            base[i] = float(calendar.get(key, fallback))
        return base
    except Exception as e:
        log_error("Calendar base computation failed", exception=e)
        raise PredictionError(f"Calendar base computation failed: {str(e)}") from e


def levels_from_bundle(bundle: dict, features: pd.DataFrame, calendar_rows: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Turn residual quantile outputs back into traffic. Older bundles without a calendar stay absolute.
    
    Args:
        bundle: Model bundle dictionary
        features: Input feature dataframe
        calendar_rows: Dataframe with calendar columns
        
    Returns:
        Tuple of (median, low, high) predictions
        
    Raises:
        PredictionError: If prediction fails
    """
    logger = get_logger()
    try:
        with Timer("levels_from_bundle"):
            x_input = features[bundle["features"]]
            med = np.asarray(bundle["median_model"].predict(x_input), dtype=float)
            lo = np.asarray(bundle["low_model"].predict(x_input), dtype=float)
            hi = np.asarray(bundle["high_model"].predict(x_input), dtype=float)
            base = calendar_base(bundle, calendar_rows)
            if base is None:
                return med, lo, hi
            return np.clip(base + med, 0, None), np.clip(base + lo, 0, None), np.clip(base + hi, 0, None)
    except Exception as e:
        log_error("Levels computation from bundle failed", exception=e)
        raise PredictionError(f"Levels from bundle failed: {str(e)}") from e


def compute_forecast_metrics(actual: pd.Series, predicted: pd.Series) -> dict:
    """Compute forecast accuracy metrics.
    
    Args:
        actual: Actual traffic values
        predicted: Predicted traffic values
        
    Returns:
        Dictionary with MAE, RMSE, R2 metrics
        
    Raises:
        PredictionError: If metric computation fails
    """
    logger = get_logger()
    try:
        with Timer("metrics_computation"):
            metrics = {
                "MAE": round(float(mean_absolute_error(actual, predicted)), 2),
                "RMSE": round(float(root_mean_squared_error(actual, predicted)), 2),
                "R2": round(float(r2_score(actual, predicted)), 4),
                "confidence_interval": "90% (5th-95th quantile band)",
            }
            logger.info(f"Computed metrics: MAE={metrics['MAE']}, RMSE={metrics['RMSE']}, R2={metrics['R2']}")
            return metrics
    except Exception as e:
        log_error("Metric computation failed", exception=e, samples=len(actual))
        raise PredictionError(f"Metric computation failed: {str(e)}") from e
