# How to Run CityPulseAI
CityPulseAI

---

## 📖 English Version

### TABLE OF CONTENTS
1. [Prerequisites](#prerequisites)
2. [Quick Start (5 minutes)](#quick-start)
3. [Running the Backend](#running-the-backend)
4. [Running the Dashboard](#running-the-dashboard)
5. [Using the Dashboard](#using-the-dashboard)
6. [Advanced Usage](#advanced-usage)
7. [Troubleshooting](#troubleshooting)
8. [System Requirements](#system-requirements)

---

### PREREQUISITES

#### Installation Requirements

**Python 3.8 or higher**
```bash
# Check if Python is installed
python --version
# or
python3 --version
```

**Required Dependencies**
The project includes `requirements.txt` with all necessary packages:
- pandas
- numpy
- scikit-learn
- xgboost
- joblib
- Flask (for UI)
- And others...

#### Installation Steps

**Step 1: Extract the ZIP file**
```bash
# Windows
tar -xf CityPulseAI_Complete.zip

# macOS/Linux
unzip CityPulseAI_Complete.zip

# Navigate to project directory
cd CityPulseAI
```

**Step 2: Install Python dependencies**
```bash
# Using pip (recommended)
pip install -r requirements.txt

# or if using pip3
pip3 install -r requirements.txt

# Windows users might use:
python -m pip install -r requirements.txt
```

**Step 3: Verify installation**
```bash
# Check if all modules import correctly
python -c "import pandas, numpy, sklearn, xgboost; print('✓ All dependencies installed')"
```

---

### QUICK START (5 Minutes)

#### Option 1: Run Dashboard Immediately

```bash
# Navigate to project directory
cd CityPulseAI

# Run the dashboard (any platform)
python launch_ui.py

# Or on macOS/Linux:
./launch_ui.sh

# Or on Windows:
launch_ui.bat
```

**What happens:**
1. ✅ Dashboard starts
2. ✅ Browser opens automatically at http://localhost:8000
3. ✅ You can interact with live metrics and forecasts

#### Option 2: Run Everything Step-by-Step

```bash
# Terminal 1: Run the ML pipeline
cd CityPulseAI
python src/citypulse/pipeline.py

# Terminal 2: Run the dashboard (after pipeline completes)
python launch_ui.py
```

---

### RUNNING THE BACKEND

#### Method 1: Run the Main ML Pipeline

```bash
cd CityPulseAI
python src/citypulse/pipeline.py
```

**What this does:**
- Loads training data (2022-2024)
- Trains the forecasting model
- Validates on 2025 data
- Tests on 2026 data
- Detects anomalies
- Saves metrics and predictions
- Generates reports

**Expected output:**
```
2026-12-13 15:30:45 - INFO - Loading data...
2026-12-13 15:30:50 - INFO - Data loaded successfully
2026-12-13 15:31:00 - INFO - Training model...
2026-12-13 15:31:30 - INFO - Model trained successfully
2026-12-13 15:31:35 - INFO - Making predictions...
2026-12-13 15:31:40 - INFO - Detecting anomalies...
2026-12-13 15:31:45 - INFO - Saving results...
2026-12-13 15:31:50 - INFO - Pipeline completed successfully!
```

**Output files created:**
- `reports/metrics.json` - Performance metrics
- `reports/test_predictions_2026.csv` - Test predictions
- `reports/future_forecast.csv` - Future forecasts
- `logs/citypulse_*.log` - Execution logs

#### Method 2: Run Analysis Scripts

**Compare anomaly detection methods:**
```bash
python compare_anomaly_methods.py
```

**Tune contamination parameter:**
```bash
python tune_contamination.py
```

---

### RUNNING THE DASHBOARD

#### Method 1: Simple Launch (Recommended)

**All platforms:**
```bash
python launch_ui.py
```

**Result:**
- ✅ Server starts at http://localhost:8000
- ✅ Browser opens automatically
- ✅ Shows real-time metrics and forecasts
- ✅ Press Ctrl+C to stop

#### Method 2: Platform-Specific Launchers

**macOS and Linux:**
```bash
# Make script executable (first time only)
chmod +x launch_ui.sh

# Run the launcher
./launch_ui.sh

# Optional: custom port
./launch_ui.sh 3000
```

**Windows:**
```bash
# Simply double-click or run from terminal
launch_ui.bat

# Optional: custom port (from command prompt)
launch_ui.bat 3000
```

#### Method 3: Advanced Options

```bash
# Custom port
python launch_ui.py --port 3000

# Don't auto-open browser
python launch_ui.py --no-open

# Custom port without auto-open
python launch_ui.py --port 3000 --no-open

# Then open browser manually
http://localhost:3000
```

---

### USING THE DASHBOARD

#### Dashboard URL
```
http://localhost:8000
```

#### Main Features

**1. Real-time Metrics**
- Current traffic flow predictions
- Confidence intervals (90.79% coverage)
- Anomaly detection status

**2. Forecasting Section**
- Next 24-hour forecast
- 7-day outlook
- Uncertainty bands
- Interactive charts

**3. Anomaly Detection**
- Current anomalies detected
- Historical anomaly timeline
- Anomaly confidence scores

**4. Performance Metrics**
- Model accuracy (MAE, RMSE)
- Prediction quality
- System health status

**5. What-if Simulation**
- Adjust parameters
- See forecast impact
- Export predictions

#### Dashboard Controls

- **Zoom:** Scroll on chart to zoom
- **Pan:** Click and drag on chart
- **Export:** Download predictions as CSV
- **Refresh:** Manual data refresh button
- **Settings:** Adjust display preferences

---

### ADVANCED USAGE

#### Run with Custom Configuration

**Edit configuration (optional):**
```bash
# View default settings
cat src/citypulse/config.py

# Modify if needed
# Then run with custom settings
python src/citypulse/pipeline.py
```

#### Run Tests

```bash
# Run unit tests
python -m pytest tests/test_pipeline.py -v

# Or without pytest
python tests/test_pipeline.py
```

#### Use Prediction API Directly

```python
from src.citypulse.predict import load_model, predict

# Load trained model
model, scaler = load_model('artifacts/model_bundle.joblib')

# Make predictions
predictions = predict(model, scaler, historical_data)

print(predictions)
```

#### Enable Debug Mode

```bash
# Set environment variable
export DEBUG=1  # macOS/Linux
set DEBUG=1     # Windows

# Then run
python src/citypulse/pipeline.py
```

#### Monitor Performance

```bash
# View logs in real-time
tail -f logs/citypulse_*.log

# Or on Windows
Get-Content logs/citypulse_*.log -Wait
```

---

### TROUBLESHOOTING

#### Problem: "Module not found" error

**Solution:**
```bash
# Reinstall dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Verify installation
python -c "import sys; print(sys.executable)"
```

#### Problem: Dashboard won't open automatically

**Solution:**
```bash
# Run without auto-open
python launch_ui.py --no-open

# Then open manually
# Browser: http://localhost:8000
```

#### Problem: Port already in use

**Solution:**
```bash
# Use different port
python launch_ui.py --port 3000

# Then visit http://localhost:3000
```

**Find and stop process (macOS/Linux):**
```bash
lsof -i :8000
kill -9 <PID>
```

**Find and stop process (Windows):**
```bash
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

#### Problem: Dependencies installation fails

**Solution:**
```bash
# Try installing with conda instead
conda create -n citypulse python=3.9
conda activate citypulse
pip install -r requirements.txt
```

#### Problem: Slow performance

**Solution:**
```bash
# Check system resources
# Monitor CPU and memory during execution
python launch_ui.py

# If needed, close other applications
# Or reduce data size for testing
```

#### Problem: Data not loading

**Solution:**
```bash
# Check if data files exist
ls -la data/processed/

# If missing, run pipeline
python src/citypulse/pipeline.py

# Check permissions
chmod 644 data/processed/*
```

---

### SYSTEM REQUIREMENTS

#### Minimum Requirements
- **OS:** Windows 10, macOS 10.14+, Ubuntu 18.04+
- **Python:** 3.8 or higher
- **RAM:** 2 GB minimum
- **Disk:** 500 MB (67 MB for data)
- **Internet:** Optional (for updates)

#### Recommended Requirements
- **OS:** Windows 11, macOS 12+, Ubuntu 20.04+
- **Python:** 3.10 or higher
- **RAM:** 4 GB or more
- **Disk:** 1 GB free space
- **Processor:** Multi-core CPU

#### Supported Browsers (for Dashboard)
- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

---

### QUICK REFERENCE COMMANDS

```bash
# Extract files
unzip CityPulseAI_Complete.zip

# Install dependencies
pip install -r requirements.txt

# Run ML pipeline
python src/citypulse/pipeline.py

# Launch dashboard
python launch_ui.py

# Run with custom port
python launch_ui.py --port 3000

# Run tests
python tests/test_pipeline.py

# View logs
tail -f logs/citypulse_*.log

# Access dashboard
# Browser: http://localhost:8000
```

---

---





---





```bash

python --version

python3 --version
```

- pandas
- numpy
- scikit-learn
- xgboost
- joblib
- Flask (  )
-  ...



```bash

tar -xf CityPulseAI_Complete.zip

# macOS/Linux
unzip CityPulseAI_Complete.zip


cd CityPulseAI
```

```bash
pip ( )
pip install -r requirements.txt

pip3
pip3 install -r requirements.txt

:
python -m pip install -r requirements.txt
```

```bash

```

---

(5 )

1:

```bash

cd CityPulseAI

( )
python launch_ui.py

macOS/Linux:
./launch_ui.sh

:
launch_ui.bat
```


2:

```bash
1:    ML
cd CityPulseAI
python src/citypulse/pipeline.py

2:   (    )
python launch_ui.py
```

---



1:    ML

```bash
cd CityPulseAI
python src/citypulse/pipeline.py
```

-      (2022-2024)
-
-   2025
-   2026
-
-
-

```
```

- reports/metrics.json -
- reports/testpredictions2026.csv -
- reports/futureforecast.csv -
- logs/citypulse*.log -

2:

```bash
python compare_anomaly_methods.py
```

```bash
python tune_contamination.py
```

---



1:   ( )

```bash
python launch_ui.py
```

-    http://localhost:8000
-
-
-   : CtrlC

2:

```bash
(  )
chmod +x launch_ui.sh


./launch_ui.sh

:
./launch_ui.sh 3000
```

```bash

launch_ui.bat

:   (  )
launch_ui.bat 3000
```

3:

```bash

python launch_ui.py --port 3000


python launch_ui.py --no-open


python launch_ui.py --port 3000 --no-open


http://localhost:3000
```

---




```
http://localhost:8000
```



-
-   ( 90.79)
-

-  24
-  7
-
-

-
-
-

-   (MAE, RMSE)
-
-

-
-
-



- **:**
- **:**
- **:**     CSV
- **:**
- **:**

---





```bash

cat src/citypulse/config.py



python src/citypulse/pipeline.py
```



```bash

python -m pytest tests/test_pipeline.py -v

pytest
python tests/test_pipeline.py
```

API

```python
from src.citypulse.predict import load_model, predict


model, scaler = load_model('artifacts/model_bundle.joblib')


predictions = predict(model, scaler, historical_data)

print(predictions)
```

Debug

```bash

export DEBUG=1  # macOS/Linux


python src/citypulse/pipeline.py
```



```bash

tail -f logs/citypulse_*.log


Get-Content logs/citypulse_*.log -Wait
```

---



:  "Module not found"

```bash

pip install --upgrade pip
pip install -r requirements.txt


python -c "import sys; print(sys.executable)"
```

:

```bash

python launch_ui.py --no-open


: http://localhost:8000
```

:

```bash

python launch_ui.py --port 3000

http://localhost:3000
```

```bash
lsof -i :8000
kill -9 <PID>
```

```bash
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

:

```bash
conda
conda create -n citypulse python=3.9
conda activate citypulse
pip install -r requirements.txt
```

:

```bash

CPU
python launch_ui.py



```

:

```bash

ls -la data/processed/


python src/citypulse/pipeline.py


chmod 644 data/processed/*
```

---




- **:**  10 macOS 10.14 Ubuntu 18.04
- **:** 3.8
- **:**  2 GB
- **:** 500 MB (67 MB  )
- **:**  ( )


- **:**  11 macOS 12 Ubuntu 20.04
- **:** 3.10
- **:** 4 GB
- **:** 1 GB
- **:** CPU

( )
- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

---



```bash

unzip CityPulseAI_Complete.zip


pip install -r requirements.txt

ML
python src/citypulse/pipeline.py


python launch_ui.py


python launch_ui.py --port 3000


python tests/test_pipeline.py


tail -f logs/citypulse_*.log


: http://localhost:8000
```

---



|  |  |
|------|-------|
|  | unzip CityPulseAIComplete.zip |
|  | pip install -r requirements.txt |
|   ML | python src/citypulse/pipeline.py |
|  | python launchui.py |
|   | python launchui.py --port 3000 |
|  | python tests/testpipeline.py |
|  | tail -f logs/citypulse*.log |
|  () | http://localhost:8000 |

---



(5 ):
```bash
1. cd CityPulseAI
2. pip install -r requirements.txt
3. python launch_ui.py
```

:
```bash
```

---



- **00READMEFIRST.md** -
- **STARTHERE.md** -
- **DOCUMENTATIONINDEX.md** -
- **UILAUNCHERGUIDE.md** -
- **IMPLEMENTATIONGUIDE.md** -

---

