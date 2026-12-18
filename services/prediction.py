# ==========================================
# SMART IRRIGATION PREDICTION ENGINE
# PHASE 6: PREDICT IRRIGATION REQUIREMENTS
# ==========================================

import sqlite3
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from statistics import mean, stdev
import math

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "..", "database", "farm.db")


# ==========================================
# CROP-SPECIFIC CONFIGURATIONS
# ==========================================

CROP_CONFIG = {
    "Wheat": {
        "trigger": 30,
        "target": 42,
        "root_depth": 600,
        "ideal_temperature": 25,
        "ideal_humidity": 55,
        "growth_stages": {
            "germination": {"days": 15, "water_factor": 1.2},
            "vegetative": {"days": 45, "water_factor": 1.0},
            "flowering": {"days": 20, "water_factor": 1.3},
            "grain_fill": {"days": 30, "water_factor": 1.1},
            "maturity": {"days": 15, "water_factor": 0.5}
        }
    },
    "Rice": {
        "trigger": 45,
        "target": 55,
        "root_depth": 300,
        "ideal_temperature": 30,
        "ideal_humidity": 75,
        "growth_stages": {
            "germination": {"days": 10, "water_factor": 1.5},
            "vegetative": {"days": 40, "water_factor": 1.3},
            "flowering": {"days": 25, "water_factor": 1.4},
            "grain_fill": {"days": 30, "water_factor": 1.2},
            "maturity": {"days": 15, "water_factor": 0.3}
        }
    },
    "Tomato": {
        "trigger": 35,
        "target": 45,
        "root_depth": 400,
        "ideal_temperature": 25,
        "ideal_humidity": 65,
        "growth_stages": {
            "seedling": {"days": 20, "water_factor": 0.8},
            "vegetative": {"days": 30, "water_factor": 1.0},
            "flowering": {"days": 25, "water_factor": 1.2},
            "fruit_set": {"days": 40, "water_factor": 1.3},
            "maturity": {"days": 20, "water_factor": 0.7}
        }
    },
    "Cotton": {
        "trigger": 30,
        "target": 42,
        "root_depth": 600,
        "ideal_temperature": 30,
        "ideal_humidity": 55,
        "growth_stages": {
            "germination": {"days": 15, "water_factor": 1.0},
            "vegetative": {"days": 50, "water_factor": 1.0},
            "flowering": {"days": 40, "water_factor": 1.4},
            "boll_development": {"days": 45, "water_factor": 1.2},
            "maturity": {"days": 20, "water_factor": 0.5}
        }
    },
    "Sugarcane": {
        "trigger": 40,
        "target": 50,
        "root_depth": 600,
        "ideal_temperature": 30,
        "ideal_humidity": 70,
        "growth_stages": {
            "planting": {"days": 30, "water_factor": 1.2},
            "tillering": {"days": 90, "water_factor": 1.3},
            "grand_growth": {"days": 120, "water_factor": 1.5},
            "maturity": {"days": 60, "water_factor": 0.8}
        }
    },
    "Maize": {
        "trigger": 30,
        "target": 42,
        "root_depth": 500,
        "ideal_temperature": 28,
        "ideal_humidity": 60,
        "growth_stages": {
            "germination": {"days": 10, "water_factor": 1.0},
            "vegetative": {"days": 45, "water_factor": 1.2},
            "flowering": {"days": 15, "water_factor": 1.5},
            "grain_fill": {"days": 35, "water_factor": 1.1},
            "maturity": {"days": 15, "water_factor": 0.4}
        }
    }
}

DEFAULT_CONFIG = {
    "trigger": 30,
    "target": 42,
    "root_depth": 400,
    "ideal_temperature": 28,
    "ideal_humidity": 60,
    "growth_stages": {
        "vegetative": {"days": 50, "water_factor": 1.0},
        "flowering": {"days": 20, "water_factor": 1.2},
        "maturity": {"days": 20, "water_factor": 0.6}
    }
}

SOIL_EFFICIENCY = {
    "Loamy": 0.85,
    "Clay": 0.75,
    "Sandy": 0.70,
    "Black Soil": 0.80,
    "Red Soil": 0.75
}


# ==========================================
# DATABASE HELPERS
# ==========================================

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_field(field_id: int) -> Optional[Dict]:
    conn = get_db()
    field = conn.execute(
        "SELECT * FROM fields WHERE id = ?", (field_id,)
    ).fetchone()
    conn.close()
    return dict(field) if field else None


def get_sensor_history(field_id: int, days: int = 30) -> List[Dict]:
    conn = get_db()
    cutoff = (datetime.now() - timedelta(days=days)).isoformat()
    history = conn.execute("""
        SELECT moisture, temperature, humidity, rainfall, timestamp
        FROM sensor_history
        WHERE field_id = ? AND timestamp >= ?
        ORDER BY timestamp ASC
    """, (field_id, cutoff)).fetchall()
    conn.close()
    return [dict(row) for row in history]


def get_recent_history(field_id: int, limit: int = 100) -> List[Dict]:
    conn = get_db()
    history = conn.execute("""
        SELECT moisture, temperature, humidity, rainfall, timestamp
        FROM sensor_history
        WHERE field_id = ?
        ORDER BY timestamp DESC, id DESC
        LIMIT ?
    """, (field_id, limit)).fetchall()
    conn.close()
    return [dict(row) for row in reversed(history)]


# ==========================================
# TREND ANALYSIS
# ==========================================

def calculate_trend(values: List[float], window: int = 5) -> float:
    if len(values) < 2:
        return 0.0

    n = min(len(values), window)
    recent = values[-n:]

    if len(recent) < 2:
        return 0.0

    x = list(range(len(recent)))
    y = recent

    x_mean = mean(x)
    y_mean = mean(y)

    numerator = sum((x[i] - x_mean) * (y[i] - y_mean) for i in range(len(x)))
    denominator = sum((x[i] - x_mean) ** 2 for i in range(len(x)))

    if denominator == 0:
        return 0.0

    return numerator / denominator


def analyze_moisture_trend(history: List[Dict]) -> Dict:
    if not history:
        return {"trend": 0.0, "direction": "stable", "confidence": 0}

    moisture_values = [h["moisture"] for h in history]
    trend = calculate_trend(moisture_values)

    if trend < -0.5:
        direction = "decreasing"
    elif trend > 0.5:
        direction = "increasing"
    else:
        direction = "stable"

    confidence = min(100, len(history) * 2)

    return {
        "trend": round(trend, 3),
        "direction": direction,
        "confidence": confidence,
        "current": moisture_values[-1],
        "average": round(mean(moisture_values), 1),
        "min": min(moisture_values),
        "max": max(moisture_values)
    }


# ==========================================
# EVAPOTRANSPIRATION ESTIMATION
# ==========================================

def estimate_et0(temperature: float, humidity: float, wind_speed: float = 2.0) -> float:
    """
    Simplified Hargreaves-Samani equation for reference evapotranspiration (ET0)
    Returns mm/day
    """
    # Using temperature-based approximation
    t_mean = temperature
    t_range = 8  # Assumed daily temperature range

    et0 = 0.0023 * (t_mean + 17.8) * (t_range ** 0.5) * 0.408

    # Adjust for humidity
    humidity_factor = 1.0 + (100 - humidity) * 0.002

    return round(et0 * humidity_factor, 2)


def calculate_crop_et(et0: float, crop_coefficient: float) -> float:
    """Calculate crop evapotranspiration"""
    return round(et0 * crop_coefficient, 2)


# ==========================================
# GROWTH STAGE DETECTION
# ==========================================

def estimate_growth_stage(field: Dict, days_since_planting: int = None) -> Tuple[str, float]:
    """
    Estimate crop growth stage based on days since planting or use default
    Returns (stage_name, water_factor)
    """
    crop = field.get("crop", "")
    config = CROP_CONFIG.get(crop, DEFAULT_CONFIG)

    if days_since_planting is None:
        # Estimate based on field creation date
        created = field.get("created_at")
        if created:
            try:
                created_date = datetime.fromisoformat(created.replace("Z", "+00:00"))
                days_since_planting = (datetime.now() - created_date).days
            except:
                days_since_planting = 30
        else:
            days_since_planting = 30

    stages = config.get("growth_stages", {})
    cumulative_days = 0

    for stage_name, stage_info in stages.items():
        cumulative_days += stage_info["days"]
        if days_since_planting <= cumulative_days:
            return stage_name, stage_info["water_factor"]

    # Return last stage if beyond all stages
    last_stage = list(stages.keys())[-1]
    return last_stage, stages[last_stage]["water_factor"]


# ==========================================
# IRRIGATION PREDICTION
# ==========================================

def predict_irrigation_schedule(field_id: int, days_ahead: int = 7) -> Dict:
    """
    Predict irrigation requirements for the next N days
    """
    field = get_field(field_id)
    if not field:
        return {"error": "Field not found"}

    crop = field.get("crop", "")
    config = CROP_CONFIG.get(crop, DEFAULT_CONFIG)
    soil_type = field.get("soil_type", "Loamy")
    efficiency = SOIL_EFFICIENCY.get(soil_type, 0.75)

    # Get recent history for trend analysis
    history = get_recent_history(field_id, 50)
    moisture_analysis = analyze_moisture_trend(history)

    current_moisture = field["moisture"]
    current_temp = field["temperature"]
    current_humidity = field["humidity"]
    rainfall = field.get("rainfall", 0)

    # Calculate environmental factor
    temp_diff = max(0, current_temp - config["ideal_temperature"])
    humidity_diff = max(0, config["ideal_humidity"] - current_humidity)

    temp_factor = temp_diff * 0.02
    humidity_factor = humidity_diff * 0.005
    environmental_factor = 1 + temp_factor + humidity_factor
    environmental_factor = min(1.30, environmental_factor)

    # Estimate daily moisture loss
    base_daily_loss = 1.5  # % per day under normal conditions
    daily_loss = base_daily_loss * environmental_factor

    # Adjust for trend
    if moisture_analysis["direction"] == "decreasing":
        daily_loss *= 1.2
    elif moisture_analysis["direction"] == "increasing":
        daily_loss *= 0.8

    # Get growth stage factor
    _, growth_factor = estimate_growth_stage(field)
    daily_loss *= growth_factor

    # Calculate ET0
    et0 = estimate_et0(current_temp, current_humidity)
    crop_kc = 1.0  # Simplified crop coefficient
    crop_et = calculate_crop_et(et0, crop_kc)

    # Predict daily moisture levels
    predictions = []
    moisture = current_moisture
    trigger = config["trigger"]
    target = config["target"]
    area_acres = field["area"]
    area_sqm = area_acres * 4046.856
    root_depth = config["root_depth"]

    irrigation_events = []
    total_water_litres = 0

    for day in range(days_ahead):
        date = datetime.now() + timedelta(days=day)

        # Simulate small daily variations
        daily_variation = (hash(str(date)) % 10 - 5) / 10  # -0.5 to 0.5

        # Moisture loss
        moisture -= daily_loss
        moisture += daily_variation

        # Check if irrigation needed
        needs_irrigation = moisture < trigger

        if needs_irrigation:
            # Calculate water requirement
            moisture_deficit = target - moisture
            net_deficit_mm = (moisture_deficit / 100) * root_depth
            gross_deficit_mm = net_deficit_mm / efficiency
            water_litres = gross_deficit_mm * area_sqm

            irrigation_events.append({
                "day": day,
                "date": date.strftime("%Y-%m-%d"),
                "predicted_moisture": round(max(0, moisture), 1),
                "water_required_litres": round(water_litres, 1),
                "water_required_m3": round(water_litres / 1000, 2),
                "priority": "Critical" if moisture < trigger - 10 else "High"
            })

            total_water_litres += water_litres
            moisture = target  # After irrigation, moisture reaches target

        predictions.append({
            "day": day,
            "date": date.strftime("%Y-%m-%d"),
            "predicted_moisture": round(max(0, min(100, moisture)), 1),
            "needs_irrigation": needs_irrigation,
            "daily_loss": round(daily_loss, 2)
        })

    # Summary
    next_irrigation_day = None
    for pred in predictions:
        if pred["needs_irrigation"]:
            next_irrigation_day = pred["day"]
            break

    return {
        "field_name": field["name"],
        "crop": crop,
        "current_moisture": current_moisture,
        "trigger_threshold": trigger,
        "target_moisture": target,
        "moisture_trend": moisture_analysis,
        "environmental_factor": round(environmental_factor, 3),
        "daily_moisture_loss_pct": round(daily_loss, 2),
        "et0_mm_day": et0,
        "growth_stage_factor": growth_factor,
        "predictions": predictions,
        "irrigation_events": irrigation_events,
        "summary": {
            "total_irrigation_events": len(irrigation_events),
            "total_water_litres": round(total_water_litres, 1),
            "total_water_m3": round(total_water_litres / 1000, 2),
            "next_irrigation_in_days": next_irrigation_day,
            "average_daily_water_litres": round(total_water_litres / max(1, len(irrigation_events)), 1) if irrigation_events else 0
        }
    }


# ==========================================
# WATER REQUIREMENT PREDICTION
# ==========================================

def predict_water_requirements(field_id: int, period_days: int = 30) -> Dict:
    """
    Predict total water requirements for a growing period
    """
    field = get_field(field_id)
    if not field:
        return {"error": "Field not found"}

    crop = field.get("crop", "")
    config = CROP_CONFIG.get(crop, DEFAULT_CONFIG)
    soil_type = field.get("soil_type", "Loamy")
    efficiency = SOIL_EFFICIENCY.get(soil_type, 0.75)

    area_acres = field["area"]
    area_sqm = area_acres * 4046.856
    root_depth = config["root_depth"]
    trigger = config["trigger"]
    target = config["target"]

    # Get history for average conditions
    history = get_recent_history(field_id, 100)
    if not history:
        return {"error": "Insufficient historical data"}

    avg_temp = mean([h["temperature"] for h in history])
    avg_humidity = mean([h["humidity"] for h in history])
    avg_rainfall = mean([h["rainfall"] for h in history])

    # Environmental factor
    temp_diff = max(0, avg_temp - config["ideal_temperature"])
    humidity_diff = max(0, config["ideal_humidity"] - avg_humidity)
    environmental_factor = 1 + temp_diff * 0.02 + humidity_diff * 0.005
    environmental_factor = min(1.30, environmental_factor)

    # Daily moisture loss
    base_daily_loss = 1.5
    daily_loss = base_daily_loss * environmental_factor

    # Growth stage factor (use average)
    stages = config.get("growth_stages", {})
    avg_growth_factor = mean([s["water_factor"] for s in stages.values()])
    daily_loss *= avg_growth_factor

    # ET0
    et0 = estimate_et0(avg_temp, avg_humidity)

    # Calculate irrigation cycle
    moisture = field["moisture"]
    cycle_days = 0
    total_water_litres = 0
    irrigation_count = 0

    for day in range(period_days):
        # Account for average rainfall
        if avg_rainfall > 0 and day % 3 == 0:  # Rain every 3 days on average
            moisture += avg_rainfall * 0.5

        moisture -= daily_loss
        moisture = max(0, min(100, moisture))

        if moisture < trigger:
            moisture_deficit = target - moisture
            net_deficit_mm = (moisture_deficit / 100) * root_depth
            gross_deficit_mm = net_deficit_mm / efficiency
            water_litres = gross_deficit_mm * area_sqm

            total_water_litres += water_litres
            irrigation_count += 1
            moisture = target
            cycle_days = 0
        else:
            cycle_days += 1

    avg_cycle = period_days / max(1, irrigation_count)

    return {
        "field_name": field["name"],
        "crop": crop,
        "period_days": period_days,
        "area_acres": area_acres,
        "soil_type": soil_type,
        "efficiency_pct": round(efficiency * 100, 1),
        "environmental_factor": round(environmental_factor, 3),
        "daily_moisture_loss_pct": round(daily_loss, 2),
        "et0_mm_day": et0,
        "predicted_irrigations": irrigation_count,
        "total_water_litres": round(total_water_litres, 1),
        "total_water_m3": round(total_water_litres / 1000, 2),
        "average_irrigation_interval_days": round(avg_cycle, 1),
        "water_per_irrigation_litres": round(total_water_litres / max(1, irrigation_count), 1),
        "water_per_irrigation_m3": round(total_water_litres / 1000 / max(1, irrigation_count), 2),
        "average_conditions": {
            "temperature": round(avg_temp, 1),
            "humidity": round(avg_humidity, 1),
            "rainfall": round(avg_rainfall, 1)
        }
    }


# ==========================================
# CROP-SPECIFIC RECOMMENDATIONS
# ==========================================

def get_crop_recommendations(field_id: int) -> Dict:
    """
    Provide crop-specific water management recommendations
    """
    field = get_field(field_id)
    if not field:
        return {"error": "Field not found"}

    crop = field.get("crop", "")
    config = CROP_CONFIG.get(crop, DEFAULT_CONFIG)
    soil_type = field.get("soil_type", "Loamy")

    # Current conditions
    moisture = field["moisture"]
    temp = field["temperature"]
    humidity = field["humidity"]
    rainfall = field.get("rainfall", 0)
    trigger = config["trigger"]
    target = config["target"]

    recommendations = []
    warnings = []

    # Moisture management
    if moisture < trigger:
        deficit = trigger - moisture
        if deficit >= 15:
            recommendations.append(f"URGENT: Soil moisture critically low ({moisture}%). Apply irrigation immediately.")
            warnings.append("Critical moisture deficit - risk of crop stress")
        else:
            recommendations.append(f"Soil moisture ({moisture}%) below threshold ({trigger}%). Schedule irrigation within 24 hours.")
            warnings.append("Moisture deficit detected")
    elif moisture > target + 10:
        recommendations.append(f"Soil moisture ({moisture}%) well above target ({target}%). Skip irrigation and check drainage.")
        warnings.append("Over-irrigation risk")
    else:
        recommendations.append(f"Soil moisture ({moisture}%) is within optimal range. Continue monitoring.")

    # Temperature management
    ideal_temp = config["ideal_temperature"]
    if temp > ideal_temp + 5:
        recommendations.append(f"High temperature ({temp}°C vs ideal {ideal_temp}°C). Increase monitoring frequency and consider mulching.")
        warnings.append("Heat stress risk")
    elif temp < ideal_temp - 5:
        recommendations.append(f"Low temperature ({temp}°C vs ideal {ideal_temp}°C). Reduce irrigation frequency.")
        warnings.append("Cold stress risk")

    # Humidity management
    ideal_humidity = config["ideal_humidity"]
    if humidity < ideal_humidity - 15:
        recommendations.append(f"Low humidity ({humidity}% vs ideal {ideal_humidity}%). Expect higher evapotranspiration.")
        warnings.append("High evaporative demand")
    elif humidity > ideal_humidity + 15:
        recommendations.append(f"High humidity ({humidity}% vs ideal {ideal_humidity}%). Monitor for fungal diseases.")
        warnings.append("Disease pressure risk")

    # Rainfall management
    if rainfall > 25:
        recommendations.append(f"Significant rainfall ({rainfall} mm). Delay irrigation and recheck soil moisture.")
    elif rainfall > 10:
        recommendations.append(f"Moderate rainfall ({rainfall} mm). Factor into irrigation scheduling.")

    # Soil-specific advice
    soil_advice = {
        "Sandy": "Sandy soil drains quickly. Use frequent, light irrigation. Consider drip irrigation.",
        "Clay": "Clay soil holds water well. Use less frequent, deeper irrigation. Avoid waterlogging.",
        "Loamy": "Loamy soil has good water retention. Standard irrigation scheduling applies.",
        "Black Soil": "Black soil cracks when dry. Maintain consistent moisture to prevent cracking.",
        "Red Soil": "Red soil has moderate retention. Monitor closely during dry periods."
    }
    recommendations.append(soil_advice.get(soil_type, "Monitor soil moisture regularly."))

    # Crop-specific advice
    crop_advice = {
        "Wheat": "Critical irrigation stages: Crown root initiation, tillering, jointing, flowering, grain filling.",
        "Rice": "Maintain standing water during vegetative and reproductive stages. Drain before harvest.",
        "Tomato": "Consistent moisture prevents blossom-end rot. Avoid water stress during fruit set.",
        "Cotton": "Water stress during flowering reduces boll set. Peak water use at peak bloom.",
        "Sugarcane": "High water demand during grand growth phase. Avoid stress during tillering.",
        "Maize": "Critical period: 2 weeks before to 2 weeks after silking. Peak demand at tasseling."
    }
    recommendations.append(crop_advice.get(crop, "Follow standard irrigation scheduling for this crop."))

    # Growth stage advice
    stage, factor = estimate_growth_stage(field)
    stage_advice = {
        "germination": "Keep soil consistently moist for uniform emergence.",
        "seedling": "Light, frequent irrigation to establish root system.",
        "planting": "Ensure adequate moisture for sett/seed germination.",
        "vegetative": "Support rapid growth with adequate water.",
        "tillering": "Critical for tiller formation. Avoid stress.",
        "grand_growth": "Peak water demand. Ensure full irrigation.",
        "jointing": "Rapid stem elongation. High water use.",
        "flowering": "Most sensitive to water stress. Irrigate on schedule.",
        "silking": "Critical for kernel set. Avoid any water deficit.",
        "boll_development": "Water stress reduces boll size and fiber quality.",
        "fruit_set": "Consistent moisture for fruit development.",
        "grain_fill": "Water stress reduces grain weight and yield.",
        "maturity": "Reduce irrigation. Allow soil to dry for harvest."
    }
    if stage in stage_advice:
        recommendations.append(f"Current stage: {stage.replace('_', ' ').title()}. {stage_advice[stage]}")

    return {
        "field_name": field["name"],
        "crop": crop,
        "soil_type": soil_type,
        "current_conditions": {
            "moisture": moisture,
            "temperature": temp,
            "humidity": humidity,
            "rainfall": rainfall
        },
        "thresholds": {
            "trigger": trigger,
            "target": target
        },
        "growth_stage": stage.replace("_", " ").title(),
        "growth_stage_factor": factor,
        "recommendations": recommendations,
        "warnings": warnings,
        "priority_actions": [r for r in recommendations if r.startswith("URGENT") or "immediately" in r.lower() or "within 24" in r.lower()]
    }


# ==========================================
# HISTORICAL PATTERN ANALYSIS
# ==========================================

def analyze_historical_patterns(field_id: int, days: int = 60) -> Dict:
    """
    Analyze historical sensor data for patterns
    """
    history = get_sensor_history(field_id, days)
    if len(history) < 10:
        return {"error": "Insufficient historical data"}

    field = get_field(field_id)
    crop = field.get("crop", "") if field else ""
    config = CROP_CONFIG.get(crop, DEFAULT_CONFIG)

    moisture_vals = [h["moisture"] for h in history]
    temp_vals = [h["temperature"] for h in history]
    humidity_vals = [h["humidity"] for h in history]
    rainfall_vals = [h["rainfall"] for h in history]

    # Calculate statistics
    stats = {
        "moisture": {
            "mean": round(mean(moisture_vals), 1),
            "std": round(stdev(moisture_vals), 1) if len(moisture_vals) > 1 else 0,
            "min": min(moisture_vals),
            "max": max(moisture_vals),
            "below_trigger_pct": round(sum(1 for m in moisture_vals if m < config["trigger"]) / len(moisture_vals) * 100, 1)
        },
        "temperature": {
            "mean": round(mean(temp_vals), 1),
            "std": round(stdev(temp_vals), 1) if len(temp_vals) > 1 else 0,
            "min": min(temp_vals),
            "max": max(temp_vals)
        },
        "humidity": {
            "mean": round(mean(humidity_vals), 1),
            "std": round(stdev(humidity_vals), 1) if len(humidity_vals) > 1 else 0,
            "min": min(humidity_vals),
            "max": max(humidity_vals)
        },
        "rainfall": {
            "total": round(sum(rainfall_vals), 1),
            "mean": round(mean(rainfall_vals), 2),
            "max": max(rainfall_vals),
            "rainy_days": sum(1 for r in rainfall_vals if r > 0)
        }
    }

    # Irrigation frequency analysis
    trigger = config["trigger"]
    below_trigger = [i for i, m in enumerate(moisture_vals) if m < trigger]

    irrigation_intervals = []
    if len(below_trigger) > 1:
        for i in range(1, len(below_trigger)):
            interval = below_trigger[i] - below_trigger[i-1]
            if interval > 1:  # Separate events
                irrigation_intervals.append(interval)

    avg_interval = mean(irrigation_intervals) if irrigation_intervals else 0

    # Pattern detection
    patterns = []

    if stats["moisture"]["below_trigger_pct"] > 40:
        patterns.append("Frequent moisture deficits - consider increasing irrigation frequency")

    if stats["temperature"]["mean"] > config["ideal_temperature"] + 3:
        patterns.append("Consistently high temperatures - higher water demand expected")

    if stats["humidity"]["mean"] < config["ideal_humidity"] - 10:
        patterns.append("Low humidity environment - increased evaporative loss")

    if stats["rainfall"]["rainy_days"] / len(history) > 0.3:
        patterns.append("Frequent rainfall - adjust irrigation to avoid over-watering")

    return {
        "field_id": field_id,
        "analysis_period_days": days,
        "total_readings": len(history),
        "statistics": stats,
        "irrigation_pattern": {
            "trigger_breaches": len(below_trigger),
            "average_interval_days": round(avg_interval, 1),
            "estimated_irrigations_per_month": round(30 / max(1, avg_interval), 1) if avg_interval > 0 else 0
        },
        "detected_patterns": patterns,
        "crop_thresholds": config
    }