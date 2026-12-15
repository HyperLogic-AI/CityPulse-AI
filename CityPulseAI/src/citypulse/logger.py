"""
Logging system for CityPulse AI
Tracks all operations, errors, and performance metrics
"""
import logging
import os
from datetime import datetime
from pathlib import Path


def setup_logger(
    log_dir: str = "logs",
    level: str = "INFO",
    name: str = "citypulse"
) -> logging.Logger:
    """
    Setup logging configuration for CityPulse AI.
    
    Initializes both file and console handlers with appropriate formatting.
    File logs contain detailed information, console logs are simplified.
    
    Args:
        log_dir (str): Directory to store log files. Default: "logs"
        level (str): Logging level - one of DEBUG, INFO, WARNING, ERROR, CRITICAL. Default: "INFO"
        name (str): Logger name identifier. Default: "citypulse"
    
    Returns:
        logging.Logger: Configured logger instance ready for use
    
    Example:
        >>> logger = setup_logger(level="DEBUG")
        >>> logger.info("System initialized")
    """
    # Create log directory if it doesn't exist
    Path(log_dir).mkdir(parents=True, exist_ok=True)
    
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        fmt="%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    simple_formatter = logging.Formatter(
        fmt="%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # File handler (detailed logs)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_handler = logging.FileHandler(
        os.path.join(log_dir, f"citypulse_{timestamp}.log")
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(detailed_formatter)
    logger.addHandler(file_handler)
    
    # Console handler (simple logs)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(simple_formatter)
    logger.addHandler(console_handler)
    
    return logger


# Global logger instance
_logger = None


def setup_logging(
    log_dir: str = "logs",
    level: str = "INFO",
    name: str = "citypulse"
) -> logging.Logger:
    """
    Alias for setup_logger() for backward compatibility.
    
    Deprecated: Use setup_logger() instead.
    """
    return setup_logger(log_dir=log_dir, level=level, name=name)


def get_logger(name: str = "citypulse") -> logging.Logger:
    """
    Get or create the global logger instance.
    
    Args:
        name (str): Logger name. Default: "citypulse"
    
    Returns:
        logging.Logger: Global logger instance
    """
    global _logger
    if _logger is None:
        _logger = setup_logging(name=name)
    return _logger


def log_operation(operation: str, **kwargs) -> None:
    """
    Log an operation with associated metadata.
    
    Args:
        operation (str): Name/description of the operation
        **kwargs: Additional metadata as key=value pairs
    
    Example:
        >>> log_operation("model_training", epochs=100, learning_rate=0.001)
    """
    logger = get_logger()
    details = " | ".join(f"{k}={v}" for k, v in kwargs.items())
    logger.info(f"OP: {operation} | {details}")


def log_error(error: str, exception: Exception = None, **kwargs) -> None:
    """
    Log an error message with optional exception and metadata.
    
    Args:
        error (str): Error description
        exception (Exception, optional): Exception object to log with traceback. Default: None
        **kwargs: Additional metadata as key=value pairs
    
    Example:
        >>> try:
        ...     1/0
        ... except ZeroDivisionError as e:
        ...     log_error("Calculation failed", exception=e, operation="divide")
    """
    logger = get_logger()
    details = " | ".join(f"{k}={v}" for k, v in kwargs.items())
    if exception:
        logger.error(f"ERR: {error} | {details}", exc_info=exception)
    else:
        logger.error(f"ERR: {error} | {details}")


def log_warning(warning: str, **kwargs) -> None:
    """
    Log a warning message with metadata.
    
    Args:
        warning (str): Warning description
        **kwargs: Additional metadata as key=value pairs
    
    Example:
        >>> log_warning("High memory usage detected", memory_percent=85.5)
    """
    logger = get_logger()
    details = " | ".join(f"{k}={v}" for k, v in kwargs.items())
    logger.warning(f"WARN: {warning} | {details}")


def log_metric(metric_name: str, value: float, **tags) -> None:
    """
    Log a numerical metric value with optional tags.
    
    Args:
        metric_name (str): Name of the metric (e.g., "MAE", "F1_Score")
        value (float): Numerical value of the metric
        **tags: Optional tags/labels for the metric
    
    Example:
        >>> log_metric("MAE", 138.16, dataset="test", model="quantile")
    """
    logger = get_logger()
    tags_str = " | ".join(f"{k}={v}" for k, v in tags.items())
    logger.info(f"METRIC: {metric_name}={value} | {tags_str}")
