"""
Performance timing and profiling for CityPulse AI
Tracks execution time and identifies bottlenecks
"""
import time
import functools
from typing import Callable, Any
from .logger import get_logger, log_metric


class Timer:
    """Context manager for timing operations"""
    
    def __init__(self, operation_name: str):
        """
        Initialize timer
        
        Args:
            operation_name: Name of operation being timed
        """
        self.operation_name = operation_name
        self.start_time = None
        self.elapsed_time = None
        self.logger = get_logger()
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.elapsed_time = time.time() - self.start_time
        
        if exc_type is None:
            self.logger.info(
                f"⏱️  {self.operation_name} completed in {self.elapsed_time:.3f}s"
            )
            log_metric(f"timing_{self.operation_name}", self.elapsed_time)
        else:
            self.logger.error(
                f"❌ {self.operation_name} failed after {self.elapsed_time:.3f}s"
            )
        
        return False


def timed(func: Callable) -> Callable:
    """
    Decorator to time function execution
    
    Usage:
        @timed
        def my_function():
            pass
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        operation_name = func.__name__
        logger = get_logger()
        
        start_time = time.time()
        logger.debug(f"Starting {operation_name}")
        
        try:
            result = func(*args, **kwargs)
            elapsed = time.time() - start_time
            logger.info(f"✓ {operation_name} completed in {elapsed:.3f}s")
            log_metric(f"timing_{operation_name}", elapsed)
            return result
        except Exception as e:
            elapsed = time.time() - start_time
            logger.error(f"✗ {operation_name} failed after {elapsed:.3f}s: {str(e)}")
            raise
    
    return wrapper


class PerformanceStats:
    """Track cumulative performance statistics"""
    
    def __init__(self):
        self.stats = {}
    
    def record(self, operation: str, elapsed_time: float):
        """Record timing for an operation"""
        if operation not in self.stats:
            self.stats[operation] = []
        self.stats[operation].append(elapsed_time)
    
    def get_summary(self) -> dict:
        """Get summary statistics for all operations"""
        summary = {}
        for op, times in self.stats.items():
            summary[op] = {
                "count": len(times),
                "total": sum(times),
                "mean": sum(times) / len(times),
                "min": min(times),
                "max": max(times)
            }
        return summary
    
    def __str__(self) -> str:
        """String representation of performance stats"""
        lines = ["Performance Summary:"]
        for op, stats in self.get_summary().items():
            lines.append(
                f"  {op}: {stats['count']} calls, "
                f"avg {stats['mean']:.3f}s, "
                f"total {stats['total']:.3f}s"
            )
        return "\n".join(lines)


# Global performance stats
_perf_stats = PerformanceStats()


def get_perf_stats() -> PerformanceStats:
    """Get global performance stats"""
    return _perf_stats
