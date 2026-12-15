# CityPulse AI: Production Integration Implementation Guide

**Version:** 1.0  
**Date:** 2026-12-13  
**Status:** Complete & Ready for Deployment

---

## Quick Start: 5-Minute Setup

### 1. Install Dependencies
```bash
cd CityPulseAI
pip install -r requirements.txt
```

### 2. Enable Logging
```bash
# Logs auto-created in logs/citypulse.log
# To enable debug output:
export DEBUG=1
```

### 3. Run Pipeline
```bash
python -c "
import sys
sys.path.insert(0, '.')
from src.citypulse.pipeline import run_pipeline
run_pipeline()
"
```

### 4. Check Logs
```bash
tail -f logs/citypulse.log
```

---

## Module Reference

### 1. Exception Handling

**Import:**
```python
from src.citypulse.exceptions import (
    CityPulseException,
    DataValidationError,
    DataPreprocessingError,
    ModelTrainingError,
    PredictionError,
    ConfigurationError,
    PersistenceError
)
```

**Usage Pattern:**
```python
try:
    model.fit(data)
except ModelTrainingError as e:
    # Specific handling for training failures
    logger.error(f"Training failed: {e}")
    # Optionally implement retry logic
except Exception as e:
    # Unexpected errors
    raise CityPulseException(f"Unexpected error: {e}") from e
```

### 2. Logging

**Import:**
```python
from src.citypulse.logger import (
    setup_logging,
    get_logger,
    log_operation,
    log_error,
    log_warning,
    log_metric
)
```

**Setup (Once per process):**
```python
setup_logging()  # Creates logs/citypulse.log
logger = get_logger(__name__)
```

**Common Operations:**
```python
# Log an operation
log_operation("data_loading", source="csv", rows=10000)

# Log a metric
log_metric("model_accuracy", 0.95, baseline=0.90)

# Log an error
try:
    risky_operation()
except Exception as e:
    log_error("Operation failed", exception=e, context="detailed_info")
    raise

# Log a warning
if unusual_condition:
    log_warning("Unusual pattern detected", severity="medium")
```

### 3. Input Validation

**Import:**
```python
from src.citypulse.validator import (
    validate_dataframe,
    validate_traffic_data,
    validate_predictions,
    validate_anomaly_scores,
    sanitize_data
)
```

**Before Processing:**
```python
# Check structure
is_valid, msg = validate_dataframe(df, required_cols=["traffic", "date"])
if not is_valid:
    raise DataValidationError(msg)

# Clean data
clean_df = sanitize_data(df)  # Fills NaN, removes duplicates

# Validate domain constraints
is_valid, msg = validate_traffic_data(df)
if not is_valid:
    raise DataValidationError(msg)
```

### 4. Performance Monitoring

**Import:**
```python
from src.citypulse.monitoring import (
    PerformanceMonitor,
    DriftDetector,
    PerformanceTracker
)
```

**Track Predictions:**
```python
monitor = PerformanceMonitor(baseline_mae=138.16, baseline_r2=0.9777)
record = monitor.record_prediction(actual, predicted)
# Automatically logs warnings if drift detected

summary = monitor.get_summary()
# Returns: {mae: {current, mean, min, max, std}, ...}

monitor.save_history("monitoring.json")
```

**Detect Distribution Shift:**
```python
detector = DriftDetector(threshold=0.05)
has_drift = detector.detect_drift(train_data, prod_data)
# Uses Kolmogorov-Smirnov test (p < 0.05 = drift)

if has_drift:
    logger.warning("Production data distribution shifted from training")
```

### 5. Performance Profiling

**Import:**
```python
from src.citypulse.timing import Timer, timed, get_perf_stats
```

**Method 1: Context Manager (Recommended)**
```python
with Timer("expensive_operation"):
    result = compute_something()
# Automatically logs: "expensive_operation completed in 2.345s"
```

**Method 2: Decorator**
```python
@timed
def my_function():
    return expensive_computation()

my_function()  # Logs execution time automatically
```

**Analyze Performance:**
```python
stats = get_perf_stats()
print(stats)  # Shows all operations with timing breakdown
```

---

## Integration Patterns

### Pattern 1: Data Processing
```python
from src.citypulse.logger import get_logger, log_operation
from src.citypulse.validator import sanitize_data, validate_traffic_data
from src.citypulse.timing import Timer
from src.citypulse.exceptions import DataValidationError

logger = get_logger(__name__)

def process_data(df):
    with Timer("data_processing"):
        # Validate
        is_valid, msg = validate_traffic_data(df)
        if not is_valid:
            raise DataValidationError(msg)
        
        # Clean
        clean_df = sanitize_data(df)
        
        # Log
        log_operation("data_processed", 
                     original_rows=len(df),
                     cleaned_rows=len(clean_df))
        
        return clean_df
```

### Pattern 2: Model Training
```python
from src.citypulse.logger import get_logger, log_error
from src.citypulse.timing import Timer
from src.citypulse.exceptions import ModelTrainingError

logger = get_logger(__name__)

def train_model(X, y):
    try:
        with Timer("model_training"):
            if len(X) == 0:
                raise ModelTrainingError("Empty training data")
            
            model = create_model()
            model.fit(X, y)
            
            logger.info(f"Model trained on {len(X)} samples")
            return model
    except Exception as e:
        log_error("Training failed", exception=e, samples=len(X))
        raise ModelTrainingError(f"Failed to train model: {e}") from e
```

### Pattern 3: Prediction & Monitoring
```python
from src.citypulse.logger import get_logger, log_error, log_metric
from src.citypulse.timing import Timer
from src.citypulse.monitoring import PerformanceMonitor
from src.citypulse.exceptions import PredictionError

logger = get_logger(__name__)
monitor = PerformanceMonitor()

def predict_and_monitor(model, X, y_actual):
    try:
        with Timer("prediction"):
            predictions = model.predict(X)
            
            # Monitor performance
            record = monitor.record_prediction(y_actual, predictions)
            
            # Log metrics
            log_metric("mae", record["mae"], baseline=138.16)
            log_metric("r2", record["r2"], baseline=0.9777)
            
            return predictions
    except Exception as e:
        log_error("Prediction failed", exception=e, samples=len(X))
        raise PredictionError(f"Prediction failed: {e}") from e
```

---

## Logging Output Examples

### Successful Operation
```
2026-12-13 14:30:45 - INFO - OP: data_loading | source=csv | rows=10000
2026-12-13 14:30:46 - INFO - ⏱️  data_loading completed in 1.234s
2026-12-13 14:30:46 - INFO - OP: model_training | samples=10000
2026-12-13 14:30:52 - INFO - METRIC: mae=138.16 | baseline=138.16
2026-12-13 14:30:52 - INFO - METRIC: r2=0.9777 | baseline=0.9777
2026-12-13 14:30:52 - INFO - ⏱️  model_training completed in 5.891s
```

### Warning: Drift Detected
```
2026-12-13 14:35:20 - WARNING - MAE drift detected: 165.42 vs baseline 138.16 (+19.8%)
2026-12-13 14:35:20 - WARNING - WARN: Consider retraining model | 
```

### Error: Training Failure
```
2026-12-13 14:40:10 - ERROR - ERR: Training failed | exception=ModelTrainingError | samples=5000
Traceback (most recent call last):
  File "forecast.py", line 85, in fit
    self.model.fit(X_train, y_train)
  ...
ModelTrainingError: Failed to train model: insufficient samples
```

---

## Configuration

### Logging Configuration
Edit as needed in `src/citypulse/logger.py`:
```python
# Log level (default: INFO)
LOG_LEVEL = "INFO"

# Log file location (default: logs/citypulse.log)
LOG_FILE = "logs/citypulse.log"

# Max log file size before rotation (default: 10MB)
MAX_LOG_SIZE = 10 * 1024 * 1024

# Number of backup log files to keep (default: 7)
BACKUP_COUNT = 7

# Debug mode (via DEBUG=1 env var)
DEBUG = os.getenv("DEBUG", "0") == "1"
```

### Monitoring Configuration
Edit as needed in `src/citypulse/monitoring.py`:
```python
# Performance baselines
BASELINE_MAE = 138.16
BASELINE_R2 = 0.9777

# Drift detection threshold (% change)
DRIFT_THRESHOLD = 10.0  # Alert if >10% change

# Kolmogorov-Smirnov p-value threshold
KS_THRESHOLD = 0.05  # Alert if p < 0.05
```

### Timing Configuration
Edit as needed in `src/citypulse/timing.py`:
```python
# Warn if operation exceeds this duration (seconds)
SLOW_OPERATION_THRESHOLD = 30.0
```

---

## Troubleshooting

### Issue: Logs not appearing
**Solution:**
```bash
# Check log file exists
ls -la logs/citypulse.log

# Check permissions
chmod 644 logs/citypulse.log

# Enable DEBUG mode
export DEBUG=1
```

### Issue: Performance degradation
**Solution:**
```python
# Profile operations
from src.citypulse.timing import get_perf_stats
stats = get_perf_stats()
print(stats)

# Look for operations > 1 second baseline
# Investigate top consumers
```

### Issue: Drift detected, model accuracy dropped
**Solution:**
```bash
# Check recent logs for data anomalies
grep "WARN\|ERROR" logs/citypulse.log | tail -20

# Check if training data changed
# Verify monitoring.json for historical trends

# Trigger model retraining
# python src/citypulse/pipeline.py --retrain
```

### Issue: Memory usage increasing
**Solution:**
```python
# Profile with timing instrumentation
# Check if monitoring history is being saved frequently
# Consider archiving monitoring_history.json

# Check for memory leaks in data processing
# Use get_perf_stats() to identify bottlenecks
```

---

## Best Practices

### 1. Always Use Try/Catch with Specific Exceptions
```python
# ✅ Good
try:
    model.fit(data)
except ModelTrainingError as e:
    log_error("Training failed", exception=e)
    # Handle gracefully or re-raise

# ❌ Bad
try:
    model.fit(data)
except:
    pass  # Silent failure!
```

### 2. Log at Operation Boundaries
```python
# ✅ Good
log_operation("started", task="preprocessing")
result = preprocess(data)
log_operation("completed", task="preprocessing", rows=len(result))

# ❌ Bad
result = preprocess(data)  # No visibility!
```

### 3. Use Timer for All CPU-Intensive Operations
```python
# ✅ Good
with Timer("feature_engineering"):
    features = extract_features(df)

# ❌ Bad
features = extract_features(df)  # Unknown runtime
```

### 4. Validate at Boundaries
```python
# ✅ Good
def predict(model, X):
    if X.empty:
        raise PredictionError("Empty input")
    return model.predict(X)

# ❌ Bad
def predict(model, X):
    return model.predict(X)  # Could fail deep in model
```

### 5. Use Structured Logging Tags
```python
# ✅ Good
log_metric("mae", 150, baseline=138, model="gb_quantile")

# ❌ Bad
logger.info(f"MAE is 150")  # Unstructured, hard to parse
```

---

## Performance Benchmarks

### Expected Operation Times (on 4-core CPU, 8GB RAM)

| Operation | Input Size | Time | Alert Threshold |
|-----------|------------|------|-----------------|
| Data Loading | 42,817 rows | 0.2s | > 2s |
| Feature Engineering | 42,817 rows | 1.5s | > 10s |
| Time Splitting | 42,817 rows | 0.1s | > 1s |
| Model Training | 32,000 rows | 3-5s | > 10s |
| Prediction | 10,817 rows | 0.8s | > 2s |
| Anomaly Scoring | 10,817 rows | 0.2s | > 1s |
| Metrics Computation | 10,817 rows | 0.1s | > 0.5s |
| **Total Pipeline** | Full | 6-8s | > 15s |

### Memory Usage

| Component | Peak Memory |
|-----------|------------|
| Data Loading | 200MB |
| Feature Engineering | 300MB |
| Model Training | 150MB |
| Prediction | 100MB |
| **Total Process** | ~500MB |

---

## Monitoring Dashboard Metrics

### Key Metrics to Track

```json
{
  "forecasting": {
    "mae": "Current MAE vs 138.16 baseline",
    "mae_trend": "7-day moving average",
    "r2": "Current R² vs 0.9777 baseline",
    "r2_trend": "7-day moving average",
    "ci_coverage": "Actual vs 90% nominal",
    "predictions_per_minute": "Throughput"
  },
  "anomaly_detection": {
    "precision": "True positive rate among detected",
    "recall": "Detection rate of true anomalies",
    "f1_score": "Harmonic mean",
    "false_alarms_per_hour": "Operational metric",
    "anomalies_detected": "Count in last 24h"
  },
  "infrastructure": {
    "operation_duration_p50": "Median latency",
    "operation_duration_p99": "99th percentile latency",
    "data_quality_issues": "NaN, duplicates handled",
    "drift_detected": "Boolean alert",
    "log_errors_per_hour": "Error rate"
  }
}
```

---

## Deployment Checklist

- [ ] All requirements installed: `pip install -r requirements.txt`
- [ ] Log directory created: `mkdir -p logs/`
- [ ] DEBUG mode disabled in production
- [ ] Monitoring export path configured
- [ ] Baseline metrics verified
- [ ] Log rotation verified (7-day retention)
- [ ] Alert thresholds configured
- [ ] On-call procedures documented
- [ ] Runbooks created for common issues
- [ ] Performance baseline established
- [ ] Logging and monitoring infrastructure operational

---

## Support Resources

### Documentation
- **PRODUCTION_HARDENING_SUMMARY.md** - Detailed architecture
- **IMPROVEMENTS.md** - Prioritized recommendations
- **FINAL_SUMMARY.md** - Academic project context
- **README.md** - Basic project overview

### Code Examples
- `tests/test_infrastructure.py` - Infrastructure testing
- `tests/test_pipeline.py` - Pipeline integration
- `src/citypulse/pipeline.py` - Full integration example
- `src/citypulse/forecast.py` - Error handling pattern
- `src/citypulse/anomalies_v2.py` - ML integration pattern

### Operational
- Monitor `logs/citypulse.log` for detailed traces
- Use `src/citypulse/timing.py` for performance analysis
- Check `monitoring_history.json` for historical trends
- Review `reports/metrics.json` for model metrics

---

**Last Updated:** 2026-12-13  
**Status:** ✅ Production Ready

*All infrastructure operational, fully integrated, backward compatible, and ready for deployment.*
