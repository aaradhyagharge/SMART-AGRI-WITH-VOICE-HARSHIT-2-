
from services.irrigation import calculate_irrigation
from services.anomaly import detect_anomalies
from services.prediction import (
    predict_irrigation_requirements,
    get_crop_recommendations,
    get_comprehensive_prediction,
    get_multi_field_prediction_summary,
    analyze_historical_trends
)
from flask import Flask, render_template, request, jsonify
import sqlite3
import random
import os
from datetime import datetime


app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database", "farm.db")

os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)


# ==========================================
# CROP-SPECIFIC IRRIGATION THRESHOLDS
# ==========================================

CROP_THRESHOLDS = {
    "Wheat": 30,
    "Rice": 45,
    "Tomato": 35,
    "Cotton": 30,
    "Sugarcane": 40,
    "Maize": 30
}


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ==========================================
# INITIALIZE DATABASE
# ==========================================

def initialize_database():

    conn = get_db()

    # Agricultural fields table

    conn.execute("""
        CREATE TABLE IF NOT EXISTS fields (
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
        )
    """)

    # Historical sensor readings table

    conn.execute("""
        CREATE TABLE IF NOT EXISTS sensor_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            field_id INTEGER,
            moisture REAL,
            temperature REAL,
            humidity REAL,
            rainfall REAL,
            timestamp TEXT,
            FOREIGN KEY(field_id) REFERENCES fields(id)
        )
    """)

    # Phase 4: Alert history database

    conn.execute("""
        CREATE TABLE IF NOT EXISTS alert_history (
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
        )
    """)

    # Phase 4: Active anomalies database

    conn.execute("""
        CREATE TABLE IF NOT EXISTS active_anomalies (
            field_id INTEGER NOT NULL,
            parameter TEXT NOT NULL,
            message TEXT NOT NULL,
            severity TEXT NOT NULL,
            PRIMARY KEY (field_id, parameter, message)
        )
    """)

    # Check whether demo fields are required

    count = conn.execute(
        "SELECT COUNT(*) FROM fields"
    ).fetchone()[0]

    if count == 0:

        demo_fields = [
            ("North Field", "Wheat", 2.5, "Loamy", 42, 29, 60, 0),
            ("South Field", "Rice", 3.0, "Clay", 65, 31, 72, 2),
            ("East Field", "Tomato", 1.5, "Sandy", 24, 37, 38, 0)
        ]

        for field in demo_fields:

            conn.execute("""
                INSERT INTO fields
                (name, crop, area, soil_type, moisture,
                 temperature, humidity, rainfall, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (*field, datetime.now().isoformat()))

    conn.commit()
    conn.close()


# ==========================================
# EXISTING FIELD STATUS
# ==========================================

def get_field_status(field):

    threshold = CROP_THRESHOLDS.get(
        field["crop"], 30
    )

    if field["moisture"] < threshold:
        irrigation = "Required"
    else:
        irrigation = "Not Required"

    alerts = []

    if field["moisture"] < threshold:
        alerts.append("Low soil moisture")

    if field["temperature"] >= 38:
        alerts.append("High temperature")

    if field["humidity"] < 25:
        alerts.append("Low humidity")

    return {
        "irrigation": irrigation,
        "alerts": alerts,
        "status": "Critical" if alerts else "Healthy"
    }


# ==========================================
# PHASE 4: AUTOMATIC ALERT RECORDING
# AND DUPLICATE ALERT PREVENTION
# ==========================================

def record_anomalies(conn, field):

    field = dict(field)

    analysis = detect_anomalies(field)

    field_id = field["id"]

    # Retrieve previously active anomalies

    previous_alerts = conn.execute("""
        SELECT parameter, message, severity
        FROM active_anomalies
        WHERE field_id = ?
    """, (field_id,)).fetchall()

    previous = {
        (row["parameter"], row["message"]): row["severity"]
        for row in previous_alerts
    }

    timestamp = datetime.now().isoformat()

    # Clear previous active state

    conn.execute("""
        DELETE FROM active_anomalies
        WHERE field_id = ?
    """, (field_id,))

    # Process currently detected anomalies

    for alert in analysis["alerts"]:

        key = (
            alert["parameter"],
            alert["message"]
        )

        previous_severity = previous.get(key)

        # Record only new alerts or severity changes

        if previous_severity != alert["severity"]:

            conn.execute("""
                INSERT INTO alert_history (
                    field_id,
                    field_name,
                    crop,
                    parameter,
                    value,
                    threshold,
                    severity,
                    message,
                    recommendation,
                    timestamp
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                field_id,
                field["name"],
                field["crop"],
                alert["parameter"],
                alert["value"],
                alert["threshold"],
                alert["severity"],
                alert["message"],
                alert["recommendation"],
                timestamp
            ))

        # Store current active anomaly

        conn.execute("""
            INSERT INTO active_anomalies (
                field_id,
                parameter,
                message,
                severity
            )
            VALUES (?, ?, ?, ?)
        """, (
            field_id,
            alert["parameter"],
            alert["message"],
            alert["severity"]
        ))

    return analysis


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():

    return render_template("index.html")


# ==========================================
# GET ALL AGRICULTURAL FIELDS
# ==========================================

@app.route("/api/fields", methods=["GET"])
def get_fields():

    conn = get_db()

    fields = conn.execute(
        "SELECT * FROM fields ORDER BY id"
    ).fetchall()

    conn.close()

    result = []

    for field in fields:

        item = dict(field)

        item.update(get_field_status(item))

        result.append(item)

    return jsonify(result)


# ==========================================
# ADD AGRICULTURAL FIELD
# ==========================================

@app.route("/api/fields", methods=["POST"])
def add_field():

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()

    crop = str(data.get("crop", "")).strip()

    area = data.get("area")

    if not name or not crop:

        return jsonify({
            "error": "Field name and crop are required"
        }), 400

    try:

        area = float(area)

        if not 0 < area <= 100000:
            raise ValueError()

    except (TypeError, ValueError):

        return jsonify({
            "error": "Enter a valid field area"
        }), 400

    soil_type = str(
        data.get("soil_type", "Loamy")
    ).strip()

    conn = get_db()

    cursor = conn.execute("""
        INSERT INTO fields
        (name, crop, area, soil_type, moisture,
         temperature, humidity, rainfall, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        name,
        crop,
        area,
        soil_type,
        random.uniform(35, 65),
        random.uniform(25, 34),
        random.uniform(40, 75),
        0,
        datetime.now().isoformat()
    ))

    field_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Field added successfully",
        "id": field_id
    }), 201


# ==========================================
# DELETE AGRICULTURAL FIELD
# ==========================================

@app.route("/api/fields/<int:field_id>", methods=["DELETE"])
def delete_field(field_id):

    conn = get_db()

    # Remove active anomalies

    conn.execute(
        "DELETE FROM active_anomalies WHERE field_id = ?",
        (field_id,)
    )

    # Remove historical sensor readings

    conn.execute(
        "DELETE FROM sensor_history WHERE field_id = ?",
        (field_id,)
    )

    # Delete agricultural field

    cursor = conn.execute(
        "DELETE FROM fields WHERE id = ?",
        (field_id,)
    )

    conn.commit()
    conn.close()

    if cursor.rowcount == 0:

        return jsonify({
            "error": "Field not found"
        }), 404

    return jsonify({
        "message": "Field deleted successfully"
    })


# ==========================================
# VIRTUAL SENSOR SIMULATION
# ==========================================

@app.route("/api/simulate", methods=["POST"])
def simulate_sensors():

    conn = get_db()

    fields = conn.execute(
        "SELECT * FROM fields"
    ).fetchall()

    for field in fields:

        # Simulate soil moisture

        moisture = max(
            5,
            min(
                95,
                field["moisture"] + random.uniform(-2.5, 2.0)
            )
        )

        # Simulate temperature

        temperature = max(
            15,
            min(
                48,
                field["temperature"] + random.uniform(-1.5, 1.5)
            )
        )

        # Simulate humidity

        humidity = max(
            15,
            min(
                95,
                field["humidity"] + random.uniform(-3, 3)
            )
        )

        # Occasional simulated rainfall

        rainfall = (
            round(random.uniform(0.5, 5), 1)
            if random.random() < 0.08
            else 0
        )

        # Rainfall can increase soil moisture

        moisture = min(
            95,
            moisture + rainfall * 0.5
        )

        # Update current field readings

        conn.execute("""
            UPDATE fields
            SET moisture = ?, temperature = ?,
                humidity = ?, rainfall = ?
            WHERE id = ?
        """, (
            round(moisture, 1),
            round(temperature, 1),
            round(humidity, 1),
            round(rainfall, 1),
            field["id"]
        ))

        # Store historical sensor readings

        conn.execute("""
            INSERT INTO sensor_history
            (field_id, moisture, temperature,
             humidity, rainfall, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            field["id"],
            round(moisture, 1),
            round(temperature, 1),
            round(humidity, 1),
            round(rainfall, 1),
            datetime.now().isoformat()
        ))

    # Phase 4: Automatic anomaly recording

    updated_fields = conn.execute(
        "SELECT * FROM fields"
    ).fetchall()

    for updated_field in updated_fields:

        record_anomalies(
            conn,
            updated_field
        )

    # Keep latest 500 readings per field

    conn.execute("""
        DELETE FROM sensor_history
        WHERE id NOT IN (
            SELECT recent.id
            FROM sensor_history AS recent
            WHERE recent.field_id = sensor_history.field_id
            ORDER BY recent.timestamp DESC, recent.id DESC
            LIMIT 500
        )
    """)

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Sensor readings updated"
    })


# ==========================================
# CENTRALIZED DASHBOARD
# ==========================================

@app.route("/api/dashboard")
def dashboard_data():

    conn = get_db()

    fields = conn.execute(
        "SELECT * FROM fields ORDER BY id"
    ).fetchall()

    result = []

    total_alerts = 0

    irrigation_count = 0

    for field in fields:

        item = dict(field)

        item.update(get_field_status(item))

        result.append(item)

        total_alerts += len(item["alerts"])

        if item["irrigation"] == "Required":

            irrigation_count += 1

    conn.close()

    return jsonify({

        "fields": result,

        "summary": {

            "total_fields": len(result),

            "alerts": total_alerts,

            "irrigation_required": irrigation_count,

            "healthy_fields": sum(
                1 for f in result
                if f["status"] == "Healthy"
            )
        }
    })


# ==========================================
# PHASE 3: HISTORICAL ENVIRONMENTAL ANALYTICS
# ==========================================

@app.route("/api/history/<int:field_id>")
def get_history(field_id):

    try:

        limit = int(
            request.args.get("limit", 100)
        )

    except (TypeError, ValueError):

        return jsonify({
            "error": "Invalid history limit"
        }), 400

    # Restrict history to maximum 500 readings

    limit = max(
        1,
        min(limit, 500)
    )

    conn = get_db()

    # Verify field exists

    field = conn.execute(
        "SELECT id FROM fields WHERE id = ?",
        (field_id,)
    ).fetchone()

    if field is None:

        conn.close()

        return jsonify({
            "error": "Field not found"
        }), 404

    # Retrieve all four environmental parameters

    history = conn.execute("""
        SELECT moisture, temperature,
               humidity, rainfall, timestamp
        FROM sensor_history
        WHERE field_id = ?
        ORDER BY timestamp DESC, id DESC
        LIMIT ?
    """, (
        field_id,
        limit
    )).fetchall()

    conn.close()

    return jsonify([
        dict(row)
        for row in reversed(history)
    ])


# ==========================================
# PHASE 2: SMART IRRIGATION ANALYSIS
# ==========================================

@app.route("/api/irrigation/<int:field_id>")
def irrigation_analysis(field_id):

    conn = get_db()

    field = conn.execute(
        "SELECT * FROM fields WHERE id = ?",
        (field_id,)
    ).fetchone()

    conn.close()

    if field is None:

        return jsonify({
            "error": "Field not found"
        }), 404

    result = calculate_irrigation(
        dict(field)
    )

    return jsonify(result)


# ==========================================
# PHASE 4: ADVANCED ANOMALY DETECTION
# ANALYZE ALL AGRICULTURAL FIELDS
# ==========================================

@app.route("/api/anomalies", methods=["GET"])
def get_anomalies():

    conn = get_db()

    fields = conn.execute(
        "SELECT * FROM fields ORDER BY id"
    ).fetchall()

    conn.close()

    results = []

    for field in fields:

        analysis = detect_anomalies(
            dict(field)
        )

        results.append(analysis)

    return jsonify({

        "total_fields": len(results),

        "normal_fields": sum(
            1 for item in results
            if item["status"] == "Normal"
        ),

        "warning_fields": sum(
            1 for item in results
            if item["status"] == "Warning"
        ),

        "critical_fields": sum(
            1 for item in results
            if item["status"] == "Critical"
        ),

        "total_alerts": sum(
            item["total_alerts"]
            for item in results
        ),

        "warning_alerts": sum(
            item["warning_count"]
            for item in results
        ),

        "critical_alerts": sum(
            item["critical_count"]
            for item in results
        ),

        "fields": results
    })


# ==========================================
# PHASE 4: INDIVIDUAL FIELD ANOMALY ANALYSIS
# ==========================================

@app.route("/api/anomalies/<int:field_id>", methods=["GET"])
def get_field_anomalies(field_id):

    conn = get_db()

    field = conn.execute(
        "SELECT * FROM fields WHERE id = ?",
        (field_id,)
    ).fetchone()

    conn.close()

    if field is None:

        return jsonify({
            "error": "Field not found"
        }), 404

    result = detect_anomalies(
        dict(field)
    )

    return jsonify(result)


# ==========================================
# PHASE 4 - STEP 6: HISTORICAL ALERTS API
# ==========================================

@app.route("/api/alerts/history", methods=["GET"])
def get_alert_history():

    field_id = request.args.get("field_id")

    severity = request.args.get("severity")

    parameter = request.args.get("parameter")

    # Get requested alert limit

    try:

        limit = int(
            request.args.get("limit", 100)
        )

    except (TypeError, ValueError):

        return jsonify({
            "error": "Invalid alert limit"
        }), 400

    # Maximum 500 historical alerts

    limit = max(
        1,
        min(limit, 500)
    )

    query = """
        SELECT *
        FROM alert_history
        WHERE 1 = 1
    """

    params = []

    # ======================================
    # FILTER BY AGRICULTURAL FIELD
    # ======================================

    if field_id and field_id != "all":

        try:

            field_id = int(field_id)

            if field_id <= 0:
                raise ValueError()

        except (TypeError, ValueError):

            return jsonify({
                "error": "Invalid field ID"
            }), 400

        query += " AND field_id = ?"

        params.append(field_id)

    # ======================================
    # FILTER BY ALERT SEVERITY
    # ======================================

    if severity and severity.lower() != "all":

        severity = severity.capitalize()

        if severity not in (
            "Warning",
            "Critical"
        ):

            return jsonify({
                "error": "Invalid severity"
            }), 400

        query += " AND severity = ?"

        params.append(severity)

    # ======================================
    # FILTER BY ENVIRONMENTAL PARAMETER
    # ======================================

    if parameter and parameter.lower() != "all":

        parameter = parameter.title()

        if parameter not in (
            "Soil Moisture",
            "Temperature",
            "Humidity",
            "Rainfall"
        ):

            return jsonify({
                "error": "Invalid parameter"
            }), 400

        query += " AND parameter = ?"

        params.append(parameter)

    # ======================================
    # SORT AND LIMIT HISTORICAL ALERTS
    # ======================================

    query += """
        ORDER BY timestamp DESC, id DESC
        LIMIT ?
    """

    params.append(limit)

    conn = get_db()

    alerts = conn.execute(
        query,
        params
    ).fetchall()

    conn.close()

    results = [
        dict(alert)
        for alert in alerts
    ]

    # Return filtered historical alerts

    return jsonify({

        "total_alerts": len(results),

        "warning_alerts": sum(
            1 for alert in results
            if alert["severity"] == "Warning"
        ),

        "critical_alerts": sum(
            1 for alert in results
            if alert["severity"] == "Critical"
        ),

        "alerts": results
    })


# ==========================================
# PHASE 4 - STEP 6: ALERT HISTORY STATISTICS
# ==========================================

@app.route("/api/alerts/statistics", methods=["GET"])
def get_alert_statistics():

    conn = get_db()

    # Total historical alerts

    total = conn.execute("""
        SELECT COUNT(*)
        FROM alert_history
    """).fetchone()[0]

    # Total warning alerts

    warnings = conn.execute("""
        SELECT COUNT(*)
        FROM alert_history
        WHERE severity = 'Warning'
    """).fetchone()[0]

    # Total critical alerts

    critical = conn.execute("""
        SELECT COUNT(*)
        FROM alert_history
        WHERE severity = 'Critical'
    """).fetchone()[0]

    # Currently active recorded anomalies

    active = conn.execute("""
        SELECT COUNT(*)
        FROM active_anomalies
    """).fetchone()[0]

    # Parameter-wise alert statistics

    parameter_stats = conn.execute("""
        SELECT parameter,
               COUNT(*) AS total
        FROM alert_history
        GROUP BY parameter
        ORDER BY total DESC
    """).fetchall()

    # Field-wise alert statistics

    field_stats = conn.execute("""
        SELECT field_id,
               field_name,
               COUNT(*) AS total
        FROM alert_history
        GROUP BY field_id, field_name
        ORDER BY total DESC
    """).fetchall()

    conn.close()

    return jsonify({

        "total_alerts": total,

        "warning_alerts": warnings,

        "critical_alerts": critical,

        "active_alerts": active,

        "parameter_statistics": [
            dict(row)
            for row in parameter_stats
        ],

        "field_statistics": [
            dict(row)
            for row in field_stats
        ]
    })


# ==========================================
# PHASE 5: PREDICTIVE IRRIGATION & CROP RECOMMENDATIONS
# ==========================================

# ------------------------------------------------------------------
# INDIVIDUAL FIELD IRRIGATION PREDICTION
# ------------------------------------------------------------------

@app.route("/api/prediction/<int:field_id>", methods=["GET"])
def get_irrigation_prediction(field_id):

    try:
        days = int(request.args.get("days", 7))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid prediction days"}), 400

    days = max(1, min(days, 30))

    conn = get_db()

    field = conn.execute(
        "SELECT * FROM fields WHERE id = ?", (field_id,)
    ).fetchone()

    conn.close()

    if field is None:
        return jsonify({"error": "Field not found"}), 404

    result = predict_irrigation_requirements(DB_PATH, field_id, days)

    if "error" in result:
        return jsonify(result), 404

    return jsonify(result)


# ------------------------------------------------------------------
# COMPREHENSIVE PREDICTION (IRRIGATION + RECOMMENDATIONS + TRENDS)
# ------------------------------------------------------------------

@app.route("/api/prediction/comprehensive/<int:field_id>", methods=["GET"])
def get_comprehensive_field_prediction(field_id):

    try:
        days = int(request.args.get("days", 7))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid prediction days"}), 400

    days = max(1, min(days, 30))

    conn = get_db()

    field = conn.execute(
        "SELECT * FROM fields WHERE id = ?", (field_id,)
    ).fetchone()

    conn.close()

    if field is None:
        return jsonify({"error": "Field not found"}), 404

    result = get_comprehensive_prediction(DB_PATH, field_id, days)

    if "error" in result:
        return jsonify(result), 404

    return jsonify(result)


# ------------------------------------------------------------------
# CROP-SPECIFIC RECOMMENDATIONS
# ------------------------------------------------------------------

@app.route("/api/recommendations/<int:field_id>", methods=["GET"])
def get_field_recommendations(field_id):

    conn = get_db()

    field = conn.execute(
        "SELECT * FROM fields WHERE id = ?", (field_id,)
    ).fetchone()

    conn.close()

    if field is None:
        return jsonify({"error": "Field not found"}), 404

    result = get_crop_recommendations(dict(field))

    return jsonify(result)


# ------------------------------------------------------------------
# HISTORICAL TREND ANALYSIS
# ------------------------------------------------------------------

@app.route("/api/trends/<int:field_id>", methods=["GET"])
def get_field_trends(field_id):

    try:
        days = int(request.args.get("days", 30))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid trend analysis days"}), 400

    days = max(1, min(days, 90))

    conn = get_db()

    field = conn.execute(
        "SELECT id FROM fields WHERE id = ?", (field_id,)
    ).fetchone()

    conn.close()

    if field is None:
        return jsonify({"error": "Field not found"}), 404

    result = analyze_historical_trends(DB_PATH, field_id, days)

    return jsonify(result)


# ------------------------------------------------------------------
# MULTI-FIELD PREDICTION SUMMARY
# ------------------------------------------------------------------

@app.route("/api/prediction/summary", methods=["GET"])
def get_prediction_summary():

    try:
        days = int(request.args.get("days", 7))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid prediction days"}), 400

    days = max(1, min(days, 30))

    result = get_multi_field_prediction_summary(DB_PATH, days)

    return jsonify(result)


# ==========================================
# START FLASK APPLICATION
# ==========================================

if __name__ == "__main__":

    initialize_database()

    app.run(
        debug=True,
        port=5000
    )
