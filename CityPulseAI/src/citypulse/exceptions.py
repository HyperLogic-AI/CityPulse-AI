"""
Custom exceptions for CityPulse AI
Provides structured error handling across the system
"""


class CityPulseException(Exception):
    """Base exception for CityPulse AI"""
    pass


class DataValidationError(CityPulseException):
    """Raised when input data fails validation"""
    pass


class ModelTrainingError(CityPulseException):
    """Raised when model training fails"""
    pass


class PredictionError(CityPulseException):
    """Raised when prediction fails"""
    pass


class AnomalyDetectionError(CityPulseException):
    """Raised when anomaly detection fails"""
    pass


class DriftDetectionError(CityPulseException):
    """Raised when drift detection fails"""
    pass


class ConfigurationError(CityPulseException):
    """Raised when configuration is invalid"""
    pass
