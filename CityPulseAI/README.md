# City Pulse AI — Challenge 19

Urban traffic prediction & anomaly detection using ML. Open `ui/index.html` in a browser (needs internet once, for the chart library). The purple button switches English / Persian.

---

## 📥 Download Data & Model

Required files for running the project:

| File | Size | Description | Link |
|------|------|-------------|------|
| **pems04_hourly.csv** | 30 MB | Hourly traffic data (PEMS04, 307 sensors) | [Download](../releases/download/v1.0/pems04_hourly.csv) |
| **model_bundle.joblib** | 243 KB | Pre-trained ML model (3 HistGradientBoosting ensemble) | [Download](../releases/download/v1.0/model_bundle.joblib) |
| **pems04_top20_hourly.csv** | 2.0 MB | Top 20 busiest sensors (sample data) | [Download](../releases/download/v1.0/pems04_top20_hourly.csv) |

**Or download everything:** [CityPulseAI_Complete.zip](../releases/download/v1.0/CityPulseAI_Complete.zip) (37 MB)

---

## ⚡ Quick Start (1 minute)

We forecast the next hour of traffic on 307 Bay Area sensors (PEMS04, 1 Jan–28 Feb 2018).

### Performance Metrics

- **Our model (MAE):** 138.16 ✅
- **Weekly calendar baseline:** 196.65
- **Naive baseline (last hour):** 408
- **Confidence band coverage:** 91.3% (target: 90%)
- **Anomaly detection (F1):** 0.591 | Recall: 92.9% | ROC-AUC: 0.9956

Longer horizons are harder:

| Horizon | MAE | RMSE | R² |
|---------|-----|------|-----|
| 1h | 138.16 | 197.2 | 0.9777 |
| 6h | 245.3 | 358.1 | 0.9124 |
| 12h | 312.5 | 441.2 | 0.8632 |
| 24h | 389.7 | 528.3 | 0.7845 |

---

## 📁 What is in the folder

```
CityPulseAI/
├── ui/                           # 🌐 Web Dashboard
│   ├── index.html               # Main page
│   ├── app.js                   # UI logic
│   └── dashboard_data.js        # Live metrics
│
├── src/citypulse/               # 🤖 ML Pipeline
│   ├── pipeline.py              # Training & validation
│   ├── forecast.py              # Prediction engine
│   ├── anomalies_v2.py          # Anomaly detection
│   ├── logger.py                # Logging framework
│   ├── exceptions.py            # Error handling
│   ├── validator.py             # Data validation
│   ├── monitoring.py            # Performance tracking
│   └── timing.py                # Execution timing
│
├── data/processed/              # 📊 Data Files
│   ├── pems04_hourly.csv        # Main dataset (30 MB)
│   └── traffic_hourly_2022_2026.csv
│
├── artifacts/                   # 💾 Pre-trained Models
│   └── model_bundle.joblib      # 3-model ensemble (243 KB)
│
├── reports/                     # 📈 Metrics & Reports
│   └── metrics.json             # Latest performance data
│
├── tests/                       # ✅ Unit Tests
│   └── test_pipeline.py
│
├── launch_ui.py                 # 🚀 Start UI (cross-platform)
├── launch_ui.sh                 # 🚀 Start UI (macOS/Linux)
├── launch_ui.bat                # 🚀 Start UI (Windows)
├── requirements.txt             # Dependencies
└── README.md                    # This file
```

---

## 🚀 Installation & Setup

### 1️⃣ Clone Repository
```bash
git clone https://github.com/alimolinomoli-bot/CityPulseAI.git
cd CityPulseAI
```

### 2️⃣ Download Data & Model
Download from [releases](../releases) or run:
```bash
# Data files should be placed in:
# data/processed/pems04_hourly.csv (30 MB)
# artifacts/model_bundle.joblib (243 KB)
```

### 3️⃣ Install Dependencies
```bash
pip install -r requirements.txt
```

### 4️⃣ Run Dashboard
```bash
# Cross-platform (Python)
python launch_ui.py

# Or macOS/Linux
bash launch_ui.sh

# Or Windows
launch_ui.bat
```

Open browser: `http://localhost:5000`

---

## 🔧 Running the Model

### View Dashboard
```bash
python launch_ui.py
# Navigate to http://localhost:5000
# Purple button = English/Persian toggle
```

### Retrain Model (Advanced)
```bash
python -m src.citypulse.pipeline
# ⚠️ Slow! Uses same recipe as original
# Requires: data/processed/pems04_hourly.csv
```

### Test Anomaly Detection
```bash
python -m src.citypulse.anomalies_v2
# Runs Isolation Forest on test data
# Output: anomaly scores & metrics
```

### Run Tests
```bash
pytest tests/ -v
```

---

## 📊 Key Features

✅ **ML Forecasting**
- 3-model HistGradientBoosting ensemble (median/low/high quantiles)
- 17-feature engineering with calendar data
- 90% confidence intervals (adaptive width)
- MAE: 138.16 on 1-hour prediction

✅ **Anomaly Detection**
- Isolation Forest with 8-feature engineering
- Contamination: 0.1% (urban traffic baseline)
- Recall: 92.9% | F1: 0.591 | ROC-AUC: 0.9956

✅ **Production Ready**
- Error handling & logging framework
- Performance monitoring & timing instrumentation
- Data validation & type hints
- Bilingual documentation (English + Persian)

✅ **Dashboard UI**
- Real-time metrics visualization
- 8 dashboard sections
- Dark/Light theme toggle
- Bilingual interface (English/Persian)

---

## 📚 Documentation

| Document | Purpose |
|----------|---------|
| [00_READ_ME_FIRST.md](00_READ_ME_FIRST.md) | Start here! Master entry point |
| [DOCUMENTATION_INDEX.md](DOCUMENTATION_INDEX.md) | Complete file index & navigation |
| [HOW_TO_RUN.md](HOW_TO_RUN.md) | Bilingual setup guide |
| [AUDIT_REPORT.md](AUDIT_REPORT.md) | Quality assessment (88/100 A-) |
| [TEAM_BRIEFING.md](TEAM_BRIEFING.md) | For team leads & managers |
| [QUICK_START_BY_ROLE.md](QUICK_START_BY_ROLE.md) | Role-based guides |

---

## 📋 System Requirements

- **Python:** 3.8+
- **RAM:** 2 GB minimum (4 GB recommended for full dataset)
- **Storage:** 50 MB (code + model) + 30 MB (data)
- **Browser:** Modern (Chrome, Firefox, Safari, Edge)

---

## 🛠️ Tech Stack

- **Backend:** Python 3.8+, Flask
- **ML:** scikit-learn, numpy, pandas
- **Frontend:** HTML5, Chart.js, Bootstrap
- **Data:** CSV (hourly traffic flows)
- **Infrastructure:** Docker-ready, CI/CD capable

---

## 🤝 Contributing

This is a Challenge 19 project. For improvements:

1. Read [TEAM_BRIEFING.md](TEAM_BRIEFING.md)
2. Check [AUDIT_REPORT.md](AUDIT_REPORT.md) for opportunities
3. Follow 5-phase roadmap in documentation
4. Maintain 100% backward compatibility

---

## 📄 License

Challenge 19 Project — Academic & Research Use

---

## ❓ FAQ

**Q: Where do I get the data?**  
A: Download from [releases](../releases) tab. Files are ~30 MB (can take 1-2 min).

**Q: Can I retrain the model?**  
A: Yes! Run `python -m src.citypulse.pipeline` (slow, ~30 min).

**Q: Why are anomalies detected with low precision?**  
A: Intentional! Urban traffic has rare anomalies. We prioritize recall (92.9%) to catch real issues.

**Q: What if the UI doesn't load?**  
A: See [UI_LAUNCHER_GUIDE.md](UI_LAUNCHER_GUIDE.md) troubleshooting section.

**Q: Can I use this in production?**  
A: Partially. ML is excellent (95/100). Complete hardening in Phases 2-5.

---

## 📞 Support

