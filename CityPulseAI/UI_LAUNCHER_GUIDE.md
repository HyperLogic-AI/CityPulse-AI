UI Launcher Guide -   City Pulse AI

/ Summary

-     (MAE, RMSE, R, CI)
-     (336  )
-   anomaly detection
-    "What-If"
-    ( / )

---

/ Quick Start

** 1:   Launcher ()**

#### macOS / Linux:
```bash
chmod +x launch_ui.sh
./launch_ui.sh
```

#### Windows:
```cmd
launch_ui.bat
```

Python ( ):
```bash
python launch_ui.py
:
python launch_ui.py --port 3000
```


---

** 2:  ( Launcher)**

```bash
cd ui
python -m http.server 8000
```

```
http://localhost:8000
```

---

/ Requirements

/ Required
- **Python 3.6** ( HTTP server)
- ** **: Chrome, Firefox, Safari, Edge

/ Optional
- Node.js  npm ( development)
- Live Server extension (VS Code)

---

/ File Structure

```
CityPulseAI/
├── launch_ui.sh          ← 🚀 Launcher Bash (macOS/Linux)
├── launch_ui.bat         ← 🚀 Launcher Batch (Windows)
└── ui/
```

---

Ports

8000   :

#### Launcher Python:
```bash
python launch_ui.py --port 3000
```

#### Bash:
```bash
./launch_ui.sh 3000
```

:
```bash
cd ui
python -m http.server 3000
```

---

/ Troubleshooting

### ❌ "Port already in use"
```bash

python launch_ui.py --port 3000
```

### ❌ "Python not found"
- Windows: Python   [python.org](https://www.python.org)
- macOS: `brew install python3`
- Linux: `sudo apt install python3` (Ubuntu/Debian)

### ❌ "index.html not found"
-    directory
- Launcher   root project


- ui/dashboarddata.js
-   reports/metrics.json
-   refresh  (F5)


```bash
python launch_ui.py --no-open
: http://localhost:8000
```

---

Dashboard

1  KPI ( )
- **MAE**:
- **RMSE**:
- **R**:
- **ROC-AUC**:  anomaly detection
- **90 CI**:

2 Timeline ()
-
-  "Jump to Anomaly Alert"    anomaly
-        :

3 What-If Simulator ()
-  **Rush Hour  Snow**:
-  **Midnight  Surge**:
-  **Evening  Drop**:

-    (0-23)
-    (///)
-

### 4️⃣ Smart City Decision
-
-
-
-
-
-

---

/ Language

-
- 🇬🇧 English


---

Dashboard


```
reports/metrics.json
├── forecasting_metrics
│   ├── MAE: 138.16
│   ├── RMSE: 197.2
│   ├── R2: 0.9777
│   └── CI: 90.79%
├── anomaly_detection_metrics
│   ├── Precision: 0.433
│   ├── Recall: 0.929
│   ├── F1_Score: 0.591
│   └── ROC_AUC: 0.9956
```


   ```bash
   python src/citypulse/pipeline.py
   ```



---

## 🛠️ Development Mode

### Live Reload (VS Code)

### Manual Testing
```bash
Terminal 1: Pipeline
python src/citypulse/pipeline.py

Terminal 2: UI Launcher
python launch_ui.py
```

---

/ Compatible Browsers

|  |  |  |
|--------|------|--------|
| Chrome | 90 |   |
| Firefox | 88 |   |
| Safari | 14 |   |
| Edge | 90 |   |
| Opera | 76 |   |

---

/ Security Notes

-   sensitive data expose
-     reports/metrics.json
-   connection
-  Local-only  (port 8000)

---

/ Support

/ FAQ

- index.html:
- style.css:
- app.js:

```nginx
server {
    listen 80;
    root /path/to/ui;
    index index.html;
}
```


---

/ Complete Examples

1:   (macOS/Linux)
```bash
cd /path/to/CityPulseAI
./launch_ui.sh
Dashboard   http://localhost:8000
```

2:   (Windows)
```cmd
cd C:\path\to\CityPulseAI
python launch_ui.py --port 3000
Dashboard  http://localhost:3000
```

3:
```bash
python launch_ui.py --no-open
: http://localhost:8000
```

---

## ✅ Verification Checklist


- [ ] Server   ( )
- [ ]
- [ ] Dashboard
- [ ] KPI    ( "-")
- [ ] Timeline slide
- [ ]  Anomaly alert
- [ ]   (FA/EN)
- [ ] Simulator slide interactive

---
