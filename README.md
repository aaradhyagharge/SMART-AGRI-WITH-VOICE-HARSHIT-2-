# Smart Agriculture - Virtual IoT Farm Monitoring System

## FastAPI backend and Supabase PostgreSQL

Use Python 3.11 from the repository root. Stop the Flask simulators and FastAPI
before importing. Use an empty `agri` schema in the intended Supabase project.
The database role needs permission to create the schema and its tables.
Keep `agri` outside the schemas exposed through the Supabase Data API.

```powershell
uv venv .venv --python 3.11
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Set `DATABASE_URL` in the ignored `.env` file to the session pooler URI
from Supabase Connect (port 5432). URL-encode the password and include
`?sslmode=require`. A process environment variable overrides the file.
Without a URL the local backend still uses SQLite. The importer refuses SQLite targets.

```powershell
.venv/Scripts/python.exe -m app.migrate_legacy
.venv/Scripts/python.exe -m app.migrate_legacy --apply
.venv/Scripts/python.exe -m uvicorn app.main:app --port 8000
```

The preview reads both Flask databases in read-only mode. The import creates
tables, refuses nonempty targets and commits all rows together. It matches
field metadata, converts acres to hectares, sets missing locations to Unknown,
and treats Flask timestamps as India time before converting to UTC. It splits
each snapshot into four sensor readings. It removes duplicate events ignoring
local IDs and uses the newest snapshot's active anomalies to mark alerts open.
The original SQLite files remain unchanged. Check `/dashboard/` and `/alerts/active`
after launch. The scheduler can generate new readings and alerts.

For an isolated integration test, install `pgserver==0.1.4` in the same
environment and run `python -m tests.check_import` with that interpreter.

## Legacy Flask application

A comprehensive Flask-based smart agriculture platform for monitoring environmental conditions, managing irrigation, detecting anomalies, and predicting water requirements across multiple agricultural fields.

## 🌾 Expected Outcomes Implemented

| # | Expected Outcome | Status | Implementation |
|---|-----------------|--------|----------------|
| 1 | **Monitor soil moisture** | ✅ Complete | Real-time sensor simulation with historical tracking via `/api/fields`, `/api/history/<field_id>` |
| 2 | **Monitor temperature** | ✅ Complete | Temperature monitoring with crop-specific thresholds in `services/anomaly.py` |
| 3 | **Monitor humidity** | ✅ Complete | Humidity tracking with anomaly detection and historical charts |
| 4 | **Monitor rainfall** | ✅ Complete | Simulated rainfall events affecting soil moisture, tracked in sensor history |
| 5 | **Monitor other parameters** | ✅ Complete | All 4 environmental parameters (moisture, temp, humidity, rainfall) monitored |
| 6 | **Centralized dashboard** | ✅ Complete | Single-page dashboard at `/` with real-time stats, field cards, sensor overview |
| 7 | **Multiple fields/locations** | ✅ Complete | Multi-field support via `/api/fields` CRUD, field selector in all modules |
| 8 | **Identify abnormal conditions** | ✅ Complete | Advanced anomaly detection in `services/anomaly.py` with crop-specific thresholds |
| 9 | **Determine irrigation need** | ✅ Complete | Smart irrigation engine in `services/irrigation.py` with priority levels |
| 10 | **Estimate water requirements** | ✅ Complete | Water calculation in litres/m³ with soil efficiency factors |
| 11 | **Alerts for unfavorable conditions** | ✅ Complete | Real-time alerts via `/api/anomalies` with Warning/Critical severity |
| 12 | **Analyze historical data** | ✅ Complete | Historical analytics at `/api/history/<field_id>` with Chart.js visualizations |
| 13 | **Predict irrigation requirements** | ✅ Complete | **NEW** - Predictive forecasting in `services/prediction.py` via `/api/prediction/<field_id>` |
| 14 | **Crop-specific recommendations** | ✅ Complete | **NEW** - Tailored water utilization advice via `/api/recommendations/<field_id>` |

---

## 🏗️ System Architecture

```
Smart_Agriculture/
├── app.py                      # Main Flask application with all API endpoints
├── requirements.txt            # Python dependencies (Flask)
├── database/
│   └── farm.db                # SQLite database (auto-initialized)
├── services/
│   ├── irrigation.py          # Smart irrigation decision engine (Phase 2)
│   ├── anomaly.py             # Advanced environmental anomaly detection (Phase 4)
│   ├── prediction.py          # Predictive analytics & crop recommendations (Phase 5) ✨ NEW
│   └── sensor_simulator.py    # Virtual IoT sensor data generation
├── static/
│   ├── css/style.css          # Complete responsive styling
│   └── js/app.js              # Frontend logic for all dashboard features
└── templates/
    └── index.html             # Single-page dashboard with all sections
```

---

## 🚀 Quick Start

```bash
# Navigate to project directory
cd Smart_Agriculture

# Install dependencies (requires internet)
pip install flask

# Run the application
python app.py

# Open browser to http://localhost:5000
```

---

## 📊 API Endpoints

### Field Management
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/fields` | List all agricultural fields |
| POST | `/api/fields` | Add new field (name, crop, area, soil_type) |
| DELETE | `/api/fields/<id>` | Delete field and all associated data |

### Sensor Simulation
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/simulate` | Update all sensor readings (runs auto every 5s) |

### Dashboard & Monitoring
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/dashboard` | Centralized dashboard summary with stats |
| GET | `/api/fields` | Field monitoring with current status |

### Historical Analytics (Phase 3)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/history/<field_id>?limit=100` | Historical sensor readings for charts |

### Smart Irrigation (Phase 2)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/irrigation/<field_id>` | Current irrigation analysis with water estimates |

### Advanced Anomaly Detection (Phase 4)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/anomalies` | All fields anomaly summary |
| GET | `/api/anomalies/<field_id>` | Individual field anomaly analysis |
| GET | `/api/alerts/history` | Filterable historical alert records |
| GET | `/api/alerts/statistics` | Alert statistics by field & parameter |

### Predictive Analytics & Recommendations (Phase 5) ✨ NEW
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/prediction/<field_id>?days=7` | Daily irrigation forecast for N days |
| GET | `/api/prediction/comprehensive/<field_id>?days=7` | Full prediction + recommendations + trends |
| GET | `/api/recommendations/<field_id>` | Crop-specific water utilization advice |
| GET | `/api/trends/<field_id>?days=30` | Historical trend analysis |
| GET | `/api/prediction/summary?days=7` | Multi-field irrigation summary |

---

## 🎯 Key Features

### 1. Multi-Field Monitoring
- Add unlimited fields with different crops (Wheat, Rice, Tomato, Cotton, Sugarcane, Maize)
- Each field has configurable soil type (Loamy, Clay, Sandy, Black Soil, Red Soil)
- Real-time status cards showing moisture, temperature, humidity, rainfall

### 2. Crop-Specific Thresholds
| Crop | Moisture Range | Temp Range | Humidity Range |
|------|---------------|------------|----------------|
| Wheat | 40-70% | 15-30°C | 40-70% |
| Rice | 60-90% | 20-35°C | 60-90% |
| Tomato | 50-75% | 18-30°C | 50-80% |
| Cotton | 35-65% | 20-35°C | 40-70% |
| Sugarcane | 55-85% | 20-35°C | 50-85% |
| Maize | 45-75% | 18-32°C | 40-80% |

### 3. Smart Irrigation Engine
- Calculates water requirements in litres & cubic metres
- Considers soil efficiency (Loamy 85%, Clay 75%, Sandy 70%)
- Adjusts for temperature & humidity stress
- Prevents over-irrigation
- Estimates irrigation duration if flow rate provided

### 4. Advanced Anomaly Detection
- Real-time detection of abnormal conditions
- Severity levels: Normal, Warning, Critical
- Automatic alert history recording (prevents duplicates)
- Filterable historical alerts by field, severity, parameter

### 5. Predictive Analytics (NEW)
- **7-30 day irrigation forecasting** based on historical trends
- **Daily predictions** for moisture, temperature, humidity
- **Priority-based scheduling** (Critical/High/Moderate/Low)
- **Total water estimation** for planning

### 6. Crop-Specific Recommendations (NEW)
- **Immediate actions** based on current conditions
- **Best practices** for water efficiency per crop & soil
- **Irrigation scheduling tips** for critical growth stages
- **Water savings estimates** vs reference 60% efficiency systems
- Crop info: critical growth stages, water sensitivity, recommended methods

### 7. Historical Trend Analysis (NEW)
- Linear trend detection for all 4 parameters
- Rate of change per day calculations
- Automated insights (e.g., "moisture decreasing at 2%/day")
- Visual summary tables

### 8. Multi-Field Summary (NEW)
- Consolidated view across all fields
- Total water requirements for farm-level planning
- Fields needing irrigation count
- Priority distribution

---

## 💻 Frontend Dashboard Sections

1. **Welcome & Quick Actions** - Refresh sensors button
2. **Summary Stats** - Total fields, healthy, irrigation needed, active alerts
3. **Field Monitoring** - Grid of field cards with live metrics
4. **Environmental Overview** - Average sensor readings across farm
5. **Smart Irrigation** - Field selector + detailed water analysis
6. **Environmental Analytics** - Historical charts (single field or compare all)
7. **Environmental Alerts** - Real-time anomalies with severity
8. **Crop Thresholds Table** - Configured ranges per field
9. **Alert Statistics** - Field-wise & parameter-wise historical stats
10. **Historical Alert Records** - Filterable alert history table
11. **Predictive Irrigation Analytics** ✨ NEW - Forecasts, recommendations, trends
12. **Multi-Field Summary** ✨ NEW - Farm-level irrigation planning

---

## 🗄️ Database Schema

```sql
-- Agricultural fields
CREATE TABLE fields (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    crop TEXT NOT NULL,
    area REAL NOT NULL,
    soil_type TEXT DEFAULT 'Loamy',
    moisture REAL DEFAULT 45,
    temperature REAL DEFAULT 30,
    humidity REAL DEFAULT 55,
    rainfall REAL DEFAULT 0,
    created_at TEXT
);

-- Historical sensor readings (500 per field retained)
CREATE TABLE sensor_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    field_id INTEGER,
    moisture REAL,
    temperature REAL,
    humidity REAL,
    rainfall REAL,
    timestamp TEXT,
    FOREIGN KEY(field_id) REFERENCES fields(id)
);

-- Alert history (permanent record)
CREATE TABLE alert_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    field_id INTEGER NOT NULL,
    field_name TEXT NOT NULL,
    crop TEXT NOT NULL,
    parameter TEXT NOT NULL,
    value REAL,
    threshold REAL,
    severity TEXT NOT NULL,
    message TEXT NOT NULL,
    recommendation TEXT,
    timestamp TEXT NOT NULL,
    FOREIGN KEY(field_id) REFERENCES fields(id)
);

-- Active anomalies (current state only)
CREATE TABLE active_anomalies (
    field_id INTEGER NOT NULL,
    parameter TEXT NOT NULL,
    message TEXT NOT NULL,
    severity TEXT NOT NULL,
    PRIMARY KEY (field_id, parameter, message)
);
```

---

## 🔧 Configuration

### Adding Custom Crops
Edit `CROP_THRESHOLDS` in `services/anomaly.py` and `CROP_CONFIG` in `services/irrigation.py`:

```python
"NewCrop": {
    "trigger": 35,
    "target": 50,
    "root_depth": 500,
    "ideal_temperature": 25,
    "ideal_humidity": 65
}
```

### Adding Custom Soil Types
Edit `SOIL_EFFICIENCY` in `services/irrigation.py`:

```python
"NewSoil": 0.80  # 80% efficiency
```

### Sensor Simulation Parameters
Modify `services/sensor_simulator.py` or the simulation logic in `app.py`:
- Moisture variation: ±2.5% per cycle
- Temperature variation: ±1.5°C per cycle
- Humidity variation: ±3% per cycle
- Rainfall probability: 8% per cycle (0.5-5mm)

---

## 📱 Responsive Design

The dashboard is fully responsive:
- **Desktop**: Full sidebar navigation, 4-column grids
- **Tablet**: 2-column grids, collapsible sections
- **Mobile**: Single-column layout, icon-only sidebar

---

## 🧪 Demo Data

On first run, 3 demo fields are created:
1. **North Field** - Wheat, 2.5 acres, Loamy soil
2. **South Field** - Rice, 3.0 acres, Clay soil
3. **East Field** - Tomato, 1.5 acres, Sandy soil

---

## 📈 Version History

- **v1.0** - Basic field monitoring & sensor simulation
- **v2.0** - Smart irrigation analysis (Phase 2)
- **v3.0** - Historical environmental analytics (Phase 3)
- **v4.0** - Advanced anomaly detection & alert history (Phase 4)
- **v5.0** - Predictive irrigation & crop recommendations (Phase 5) ✨ **CURRENT**

---

## 📄 License

Educational/Research use. All sensor readings are simulated for demonstration purposes.
