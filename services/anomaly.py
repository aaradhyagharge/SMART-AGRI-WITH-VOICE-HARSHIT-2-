
# ==========================================
# SMART AGRICULTURE - ANOMALY DETECTION
# PHASE 4
# ==========================================


# Crop-specific environmental thresholds

CROP_THRESHOLDS = {

    "Wheat": {
        "moisture": (40, 70),
        "temperature": (15, 30),
        "humidity": (40, 70)
    },

    "Rice": {
        "moisture": (60, 90),
        "temperature": (20, 35),
        "humidity": (60, 90)
    },

    "Tomato": {
        "moisture": (50, 75),
        "temperature": (18, 30),
        "humidity": (50, 80)
    },

    "Cotton": {
        "moisture": (35, 65),
        "temperature": (20, 35),
        "humidity": (40, 70)
    },

    "Sugarcane": {
        "moisture": (55, 85),
        "temperature": (20, 35),
        "humidity": (50, 85)
    },

    "Maize": {
        "moisture": (45, 75),
        "temperature": (18, 32),
        "humidity": (40, 80)
    }
}


# Default thresholds for unknown crops

DEFAULT_THRESHOLDS = {
    "moisture": (40, 75),
    "temperature": (15, 35),
    "humidity": (40, 80)
}


# Critical deviation from normal range

CRITICAL_DEVIATION = {
    "moisture": 15,
    "temperature": 5,
    "humidity": 15
}


# ==========================================
# CREATE STRUCTURED ALERT
# ==========================================

def create_alert(
    parameter,
    value,
    threshold,
    severity,
    message,
    recommendation
):

    return {
        "parameter": parameter,
        "value": value,
        "threshold": threshold,
        "severity": severity,
        "message": message,
        "recommendation": recommendation
    }


# ==========================================
# DETECT ENVIRONMENTAL ANOMALIES
# ==========================================

def detect_anomalies(field):

    field = dict(field)

    crop = field.get("crop", "")

    thresholds = CROP_THRESHOLDS.get(
        crop,
        DEFAULT_THRESHOLDS
    )

    moisture = float(field["moisture"])
    temperature = float(field["temperature"])
    humidity = float(field["humidity"])
    rainfall = float(field["rainfall"])

    alerts = []


    # ======================================
    # SOIL MOISTURE DETECTION
    # ======================================

    min_moisture, max_moisture = thresholds["moisture"]

    if moisture < min_moisture:

        severity = (
            "Critical"
            if min_moisture - moisture >= 15
            else "Warning"
        )

        alerts.append(create_alert(
            "Soil Moisture",
            moisture,
            min_moisture,
            severity,
            "Low soil moisture detected",
            "Check irrigation requirements and soil conditions."
        ))

    elif moisture > max_moisture:

        severity = (
            "Critical"
            if moisture - max_moisture >= 15
            else "Warning"
        )

        alerts.append(create_alert(
            "Soil Moisture",
            moisture,
            max_moisture,
            severity,
            "Excessive soil moisture detected",
            "Avoid unnecessary irrigation and inspect drainage."
        ))


    # ======================================
    # TEMPERATURE DETECTION
    # ======================================

    min_temp, max_temp = thresholds["temperature"]

    if temperature > max_temp:

        severity = (
            "Critical"
            if temperature - max_temp >= 5
            else "Warning"
        )

        alerts.append(create_alert(
            "Temperature",
            temperature,
            max_temp,
            severity,
            "High temperature detected",
            "Monitor crop heat stress and soil moisture."
        ))

    elif temperature < min_temp:

        severity = (
            "Critical"
            if min_temp - temperature >= 5
            else "Warning"
        )

        alerts.append(create_alert(
            "Temperature",
            temperature,
            min_temp,
            severity,
            "Low temperature detected",
            "Inspect crops for possible cold stress."
        ))


    # ======================================
    # HUMIDITY DETECTION
    # ======================================

    min_humidity, max_humidity = thresholds["humidity"]

    if humidity < min_humidity:

        severity = (
            "Critical"
            if min_humidity - humidity >= 15
            else "Warning"
        )

        alerts.append(create_alert(
            "Humidity",
            humidity,
            min_humidity,
            severity,
            "Low humidity detected",
            "Monitor moisture loss and crop water requirements."
        ))

    elif humidity > max_humidity:

        severity = (
            "Critical"
            if humidity - max_humidity >= 15
            else "Warning"
        )

        alerts.append(create_alert(
            "Humidity",
            humidity,
            max_humidity,
            severity,
            "High humidity detected",
            "Monitor crops for possible fungal disease."
        ))


    # ======================================
    # RAINFALL DETECTION
    # ======================================

    if rainfall >= 50:

        alerts.append(create_alert(
            "Rainfall",
            rainfall,
            50,
            "Critical",
            "Very high rainfall reading detected",
            "Inspect field drainage and possible waterlogging."
        ))

    elif rainfall >= 25:

        alerts.append(create_alert(
            "Rainfall",
            rainfall,
            25,
            "Warning",
            "High rainfall reading detected",
            "Reassess irrigation requirements."
        ))


    # ======================================
    # OVERALL FIELD SEVERITY
    # ======================================

    if any(
        alert["severity"] == "Critical"
        for alert in alerts
    ):

        overall_status = "Critical"

    elif alerts:

        overall_status = "Warning"

    else:

        overall_status = "Normal"


    # ======================================
    # RETURN ANALYSIS
    # ======================================

    return {
        "field_id": field.get("id"),
        "field_name": field.get("name"),
        "crop": crop,
        "status": overall_status,
        "total_alerts": len(alerts),

        "warning_count": sum(
            1 for alert in alerts
            if alert["severity"] == "Warning"
        ),

        "critical_count": sum(
            1 for alert in alerts
            if alert["severity"] == "Critical"
        ),

        "thresholds": thresholds,
        "alerts": alerts
    }
