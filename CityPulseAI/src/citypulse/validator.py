"""
Data validation and input checking for CityPulse AI
Ensures data quality before processing
"""
import pandas as pd
import numpy as np
from typing import Tuple, List
from .exceptions import DataValidationError
from .logger import get_logger, log_warning


def validate_dataframe(
    df: pd.DataFrame,
    required_columns: List[str],
    min_rows: int = 1,
    max_missing_pct: float = 0.1,
    name: str = "data"
) -> Tuple[bool, str]:
    """
    Validate a dataframe for required columns and data quality
    
    Args:
        df: DataFrame to validate
        required_columns: List of required column names
        min_rows: Minimum number of rows required
        max_missing_pct: Maximum percentage of missing values allowed
        name: Name of dataframe for error messages
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    logger = get_logger()
    
    if not isinstance(df, pd.DataFrame):
        msg = f"{name} is not a DataFrame"
        logger.error(f"Validation failed: {msg}")
        return False, msg
    
    if len(df) < min_rows:
        msg = f"{name} has {len(df)} rows, minimum {min_rows} required"
        logger.error(f"Validation failed: {msg}")
        return False, msg
    
    missing_cols = set(required_columns) - set(df.columns)
    if missing_cols:
        msg = f"{name} missing columns: {missing_cols}"
        logger.error(f"Validation failed: {msg}")
        return False, msg
    
    missing_pct = df[required_columns].isna().sum().sum() / (len(df) * len(required_columns))
    if missing_pct > max_missing_pct:
        msg = f"{name} has {missing_pct*100:.1f}% missing values, max {max_missing_pct*100:.1f}% allowed"
        logger.warning(f"Validation warning: {msg}")
    
    return True, ""


def validate_traffic_data(df: pd.DataFrame) -> Tuple[bool, str]:
    """
    Validate traffic dataset format and content
    
    Args:
        df: Traffic dataframe to validate
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    logger = get_logger()
    
    required_cols = ["date_time", "traffic_volume"]
    is_valid, msg = validate_dataframe(df, required_cols, min_rows=100, name="traffic_data")
    
    if not is_valid:
        return False, msg
    
    # Check traffic volume values
    if (df["traffic_volume"] < 0).any():
        msg = "traffic_volume contains negative values"
        logger.error(f"Validation failed: {msg}")
        return False, msg
    
    if (df["traffic_volume"] > 100000).any():
        msg = "traffic_volume contains unrealistic values (>100000)"
        logger.error(f"Validation failed: {msg}")
        return False, msg
    
    # Check date_time format
    try:
        pd.to_datetime(df["date_time"])
    except Exception as e:
        msg = f"date_time column cannot be parsed: {str(e)}"
        logger.error(f"Validation failed: {msg}")
        return False, msg
    
    return True, ""


def validate_predictions(
    predictions: np.ndarray,
    expected_length: int = None,
    max_value: float = 100000
) -> Tuple[bool, str]:
    """
    Validate prediction output
    
    Args:
        predictions: Prediction array to validate
        expected_length: Expected length of predictions
        max_value: Maximum realistic prediction value
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    logger = get_logger()
    
    if not isinstance(predictions, np.ndarray):
        msg = "predictions is not a numpy array"
        logger.error(f"Validation failed: {msg}")
        return False, msg
    
    if np.isnan(predictions).any():
        msg = f"predictions contain {np.isnan(predictions).sum()} NaN values"
        logger.error(f"Validation failed: {msg}")
        return False, msg
    
    if np.isinf(predictions).any():
        msg = f"predictions contain {np.isinf(predictions).sum()} infinite values"
        logger.error(f"Validation failed: {msg}")
        return False, msg
    
    if (predictions < 0).any():
        count = (predictions < 0).sum()
        log_warning(f"predictions contain {count} negative values")
    
    if (predictions > max_value).any():
        count = (predictions > max_value).sum()
        log_warning(f"predictions contain {count} unrealistic values")
    
    if expected_length and len(predictions) != expected_length:
        msg = f"predictions length {len(predictions)}, expected {expected_length}"
        logger.error(f"Validation failed: {msg}")
        return False, msg
    
    return True, ""


def validate_anomaly_scores(
    scores: np.ndarray,
    expected_length: int = None
) -> Tuple[bool, str]:
    """
    Validate anomaly detection scores
    
    Args:
        scores: Anomaly scores array
        expected_length: Expected length of scores
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    logger = get_logger()
    
    if not isinstance(scores, np.ndarray):
        msg = "scores is not a numpy array"
        logger.error(f"Validation failed: {msg}")
        return False, msg
    
    if np.isnan(scores).any():
        msg = f"scores contain {np.isnan(scores).sum()} NaN values"
        logger.error(f"Validation failed: {msg}")
        return False, msg
    
    if expected_length and len(scores) != expected_length:
        msg = f"scores length {len(scores)}, expected {expected_length}"
        logger.error(f"Validation failed: {msg}")
        return False, msg
    
    return True, ""


def sanitize_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean and sanitize data
    
    Args:
        df: Input dataframe
    
    Returns:
        Cleaned dataframe
    """
    logger = get_logger()
    df_clean = df.copy()
    
    # Fill NaN values with column median
    numeric_cols = df_clean.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        if df_clean[col].isna().any():
            count = df_clean[col].isna().sum()
            df_clean[col].fillna(df_clean[col].median(), inplace=True)
            log_warning(f"Filled {count} NaN values in {col}")
    
    # Remove duplicates
    if df_clean.duplicated().any():
        count = df_clean.duplicated().sum()
        df_clean = df_clean.drop_duplicates()
        log_warning(f"Removed {count} duplicate rows")
    
    return df_clean
