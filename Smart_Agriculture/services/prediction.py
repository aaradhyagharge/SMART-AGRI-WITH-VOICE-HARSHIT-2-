# ==========================================
# SMART AGRICULTURE - IRRIGATION PREDICTION
# PHASE 5: PREDICTIVE ANALYTICS
# ==========================================

import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from services.irrigation import calculate_irrigation, CROP_CONFIG, SOIL_EFFICIENCY, DEFAULT_CONFIG


# ==========================================
# DATABASE HELPER
# ==========================================

def get_db_connection(db_path: str):
    """Get database connection with row factory."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


# ==========================================
# HISTORICAL DATA ANALYSIS
# ==========================================

def analyze_historical_trends(
    db_path: str,
    field_id: int,
    days: int = 30
) -> Dict[str, Any]:
    """
    Analyze historical sensor data to identify trends and patterns.
    Returns trend analysis for each environmental parameter.
    """
    conn = get_db_connection(db_path)

    # Calculate cutoff date
    cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()

    history = conn.execute("""
        SELECT moisture, temperature, humidity, rainfall, timestamp
        FROM sensor_history
        WHERE field_id = ? AND timestamp >= ?
        ORDER BY timestamp ASC
    """, (field_id, cutoff_date)).fetchall()

    conn.close()

    if not history:
        return {
            "has_data": False,
            "message": "Insufficient historical data for trend analysis"
        }

    # Convert to list of dicts
    readings = [dict(row) for row in history]

    # Calculate trends for each parameter
    trends = {}
    for param in ["moisture", "temperature", "humidity", "rainfall"]:
        values = [r[param] for r in readings]

        if len(values) < 2:
            trends[param] = {"trend": "insufficient_data", "change": 0, "avg": values[0] if values else 0}
            continue

        # Simple linear trend (first vs last)
        change = values[-1] - values[0]
        avg = sum(values) / len(values)

        # Determine trend direction
        if abs(change) < 0.5:
            trend_direction = "stable"
        elif change > 0:
            trend_direction = "increasing"
        else:
            trend_direction = "decreasing"

        # Calculate rate of change per day
        rate_per_day = change / max(1, len(values) / 24)  # Assuming hourly readings

        trends[param] = {
            "trend": trend_direction,
            "total_change": round(change, 2),
            "avg": round(avg, 2),
            "min": round(min(values), 2),
            "max": round(max(values), 2),
            "rate_per_day": round(rate_per_day, 3),
            "readings_count": len(values)
        }

    return {
        "has_data": True,
        "period_days": days,
        "total_readings": len(readings),
        "trends": trends,
        "latest_reading": readings[-1],
        "first_reading": readings[0]
    }


# ==========================================
# IRRIGATION REQUIREMENT PREDICTION
# ==========================================

def predict_irrigation_requirements(
    db_path: str,
    field_id: int,
    prediction_days: int = 7
) -> Dict[str, Any]:
    """
    Predict irrigation requirements for the next N days based on
    historical trends and current conditions.
    """
    conn = get_db_connection(db_path)

    # Get current field data
    field = conn.execute("SELECT * FROM fields WHERE id = ?", (field_id,)).fetchone()

    if not field:
        conn.close()
        return {"error": "Field not found"}

    field = dict(field)

    # Analyze historical trends (last 30 days)
    trends = analyze_historical_trends(db_path, field_id, days=30)

    conn.close()

    if not trends.get("has_data"):
        return {
            "field_id": field_id,
            "field_name": field["name"],
            "crop": field["crop"],
            "error": "Insufficient historical data for prediction"
        }

    # Get crop configuration
    crop = field["crop"]
    config = CROP_CONFIG.get(crop, DEFAULT_CONFIG)
    trigger = config["trigger"]
    target = config["target"]

    # Current conditions
    current_moisture = field["moisture"]
    current_temp = field["temperature"]
    current_humidity = field["humidity"]

    # Predict moisture trend
    moisture_trend = trends["trends"].get("moisture", {})
    moisture_rate = moisture_trend.get("rate_per_day", 0)

    # Predict temperature trend (affects evaporation)
    temp_trend = trends["trends"].get("temperature", {})
    temp_rate = temp_trend.get("rate_per_day", 0)

    # Predict humidity trend
    humidity_trend = trends["trends"].get("humidity", {})
    humidity_rate = humidity_trend.get("rate_per_day", 0)

    # Generate daily predictions
    predictions = []
    predicted_moisture = current_moisture
    predicted_temp = current_temp
    predicted_humidity = current_humidity

    for day in range(1, prediction_days + 1):
        # Apply trends
        predicted_moisture += moisture_rate
        predicted_temp += temp_rate
        predicted_humidity += humidity_rate

        # Clamp values to realistic ranges
        predicted_moisture = max(5, min(95, predicted_moisture))
        predicted_temp = max(10, min(50, predicted_temp))
        predicted_humidity = max(10, min(100, predicted_humidity))

        # Calculate irrigation need for this day
        # Use simplified environmental factor
        temp_diff = max(0, predicted_temp - config["ideal_temperature"])
        humidity_diff = max(0, config["ideal_humidity"] - predicted_humidity)

        env_factor = 1 + (temp_diff * 0.02) + (humidity_diff * 0.005)
        env_factor = min(1.30, env_factor)

        adjusted_trigger = min(target, trigger + (env_factor - 1) * 10)

        moisture_deficit = max(0, target - predicted_moisture)
        irrigation_needed = predicted_moisture < adjusted_trigger and moisture_deficit > 0

        if irrigation_needed:
            net_water_depth = (moisture_deficit / 100) * config["root_depth"]
            area_sqm = field["area"] * 4046.856
            soil = field.get("soil_type", "Loamy")
            efficiency = SOIL_EFFICIENCY.get(soil, 0.75)
            gross_water_depth = net_water_depth / efficiency
            water_litres = gross_water_depth * area_sqm
        else:
            water_litres = 0

        # Determine priority
        if predicted_moisture < adjusted_trigger - 15:
            priority = "Critical"
        elif predicted_moisture < adjusted_trigger - 8:
            priority = "High"
        elif predicted_moisture < adjusted_trigger:
            priority = "Moderate"
        else:
            priority = "Low"

        predictions.append({
            "day": day,
            "date": (datetime.now() + timedelta(days=day)).strftime("%Y-%m-%d"),
            "predicted_moisture": round(predicted_moisture, 1),
            "predicted_temperature": round(predicted_temp, 1),
            "predicted_humidity": round(predicted_humidity, 1),
            "adjusted_trigger": round(adjusted_trigger, 1),
            "irrigation_needed": irrigation_needed,
            "priority": priority,
            "estimated_water_litres": round(water_litres, 2) if irrigation_needed else 0,
            "estimated_water_m3": round(water_litres / 1000, 3) if irrigation_needed else 0
        })

    # Summary
    irrigation_days = [p for p in predictions if p["irrigation_needed"]]
    total_water = sum(p["estimated_water_litres"] for p in predictions)

    return {
        "field_id": field_id,
        "field_name": field["name"],
        "crop": field["crop"],
        "prediction_period_days": prediction_days,
        "current_conditions": {
            "moisture": current_moisture,
            "temperature": current_temp,
            "humidity": current_humidity
        },
        "trend_analysis": {
            "moisture_trend": moisture_trend.get("trend", "unknown"),
            "temperature_trend": temp_trend.get("trend", "unknown"),
            "humidity_trend": humidity_trend.get("trend", "unknown")
        },
        "daily_predictions": predictions,
        "summary": {
            "irrigation_days": len(irrigation_days),
            "total_estimated_water_litres": round(total_water, 2),
            "total_estimated_water_m3": round(total_water / 1000, 3),
            "avg_daily_water_litres": round(total_water / prediction_days, 2) if prediction_days > 0 else 0,
            "max_priority": max([p["priority"] for p in predictions], key=lambda x: ["Low", "Moderate", "High", "Critical"].index(x)) if predictions else "Low"
        }
    }


# ==========================================
# CROP-SPECIFIC WATER UTILIZATION RECOMMENDATIONS
# ==========================================

def get_crop_recommendations(field: Dict[str, Any]) -> Dict[str, Any]:
    """
    Provide crop-specific recommendations for efficient water utilization
    based on crop type, soil type, and current conditions.
    """
    crop = field["crop"]
    soil_type = field.get("soil_type", "Loamy")
    area_acres = field["area"]
    moisture = field["moisture"]
    temperature = field["temperature"]
    humidity = field["humidity"]

    config = CROP_CONFIG.get(crop, DEFAULT_CONFIG)
    efficiency = SOIL_EFFICIENCY.get(soil_type, 0.75)

    recommendations = []
    best_practices = []
    scheduling_tips = []

    # Crop-specific recommendations
    crop_recommendations = {
        "Wheat": {
            "critical_growth_stages": ["Crown root initiation", "Tillering", "Jointing", "Booting", "Flowering", "Grain filling"],
            "water_sensitivity": "Moderate - most sensitive during flowering and grain filling",
            "irrigation_method": "Border/furrow or sprinkler irrigation",
            "frequency": "Every 7-10 days during critical stages"
        },
        "Rice": {
            "critical_growth_stages": ["Transplanting", "Tillering", "Panicle initiation", "Flowering", "Grain filling"],
            "water_sensitivity": "High - requires standing water during most growth stages",
            "irrigation_method": "Flood irrigation (maintain 2-5 cm standing water)",
            "frequency": "Continuous flooding or every 3-5 days"
        },
        "Tomato": {
            "critical_growth_stages": ["Transplanting", "Flowering", "Fruit setting", "Fruit development"],
            "water_sensitivity": "High - sensitive to both water deficit and excess",
            "irrigation_method": "Drip irrigation (recommended) or furrow",
            "frequency": "Daily or every 2 days with drip; every 5-7 days with furrow"
        },
        "Cotton": {
            "critical_growth_stages": ["Squaring", "Flowering", "Boll development"],
            "water_sensitivity": "Moderate to High - most critical during flowering and boll development",
            "irrigation_method": "Drip or furrow irrigation",
            "frequency": "Every 7-12 days depending on soil and weather"
        },
        "Sugarcane": {
            "critical_growth_stages": ["Germination", "Tillering", "Grand growth", "Maturity"],
            "water_sensitivity": "High - highest water requirement among field crops",
            "irrigation_method": "Drip irrigation (recommended) or furrow",
            "frequency": "Every 7-10 days during grand growth phase"
        },
        "Maize": {
            "critical_growth_stages": ["V6-V8 (knee-high)", "Tasseling", "Silking", "Grain filling"],
            "water_sensitivity": "High - most critical during tasseling and silking",
            "irrigation_method": "Drip, sprinkler, or furrow irrigation",
            "frequency": "Every 5-8 days during critical stages"
        }
    }

    crop_info = crop_recommendations.get(crop, {})

    # Current status based recommendations
    if moisture < config["trigger"]:
        recommendations.append({
            "type": "immediate",
            "title": "Irrigation Required",
            "message": f"Soil moisture ({moisture}%) is below the {crop} trigger threshold ({config['trigger']}%). Schedule irrigation immediately.",
            "priority": "High"
        })
    elif moisture < config["target"]:
        recommendations.append({
            "type": "planning",
            "title": "Approaching Irrigation Threshold",
            "message": f"Soil moisture ({moisture}%) is approaching the {crop} trigger threshold ({config['trigger']}%). Plan irrigation within 2-3 days.",
            "priority": "Medium"
        })
    else:
        recommendations.append({
            "type": "maintenance",
            "title": "Adequate Moisture",
            "message": f"Soil moisture ({moisture}%) is at or above the {crop} target ({config['target']}%). No immediate irrigation needed.",
            "priority": "Low"
        })

    # Temperature-based recommendations
    if temperature > config["ideal_temperature"] + 5:
        recommendations.append({
            "type": "adaptation",
            "title": "High Temperature Stress",
            "message": f"Temperature ({temperature}°C) is significantly above ideal ({config['ideal_temperature']}°C) for {crop}. Increase irrigation frequency and consider mulching.",
            "priority": "High"
        })
        best_practices.append("Apply mulch to reduce soil evaporation")
        best_practices.append("Consider evening/early morning irrigation to minimize evaporation losses")
        scheduling_tips.append("Increase irrigation frequency by 20-30% during heat waves")

    # Humidity-based recommendations
    if humidity < config["ideal_humidity"] - 15:
        recommendations.append({
            "type": "adaptation",
            "title": "Low Humidity - Increased Evaporation",
            "message": f"Humidity ({humidity}%) is well below ideal ({config['ideal_humidity']}%) for {crop}. Evapotranspiration rates will be higher.",
            "priority": "Medium"
        })
        best_practices.append("Use drip irrigation to deliver water directly to root zone")
        scheduling_tips.append("Monitor soil moisture more frequently (daily) during low humidity periods")

    # Soil-specific recommendations
    soil_recommendations = {
        "Sandy": [
            "Low water holding capacity - irrigate more frequently with smaller amounts",
            "Drip irrigation highly recommended to reduce deep percolation losses",
            "Consider adding organic matter to improve water retention"
        ],
        "Clay": [
            "High water holding capacity - irrigate less frequently but with larger amounts",
            "Risk of waterlogging - ensure proper drainage",
            "Allow soil to dry slightly between irrigations to promote root aeration"
        ],
        "Loamy": [
            "Ideal soil type for most crops - balanced water retention and drainage",
            "Standard irrigation scheduling applies",
            "Good for both surface and drip irrigation methods"
        ],
        "Black Soil": [
            "High clay content - cracks when dry, expands when wet",
            "Deep irrigation less frequently to encourage deep root growth",
            "Monitor for waterlogging during heavy rains"
        ],
        "Red Soil": [
            "Moderate water holding capacity - similar to loamy but may need more frequent irrigation",
            "Often low in organic matter - consider soil amendments",
            "Good drainage reduces waterlogging risk"
        ]
    }

    soil_best_practices = soil_recommendations.get(soil_type, soil_recommendations["Loamy"])
    best_practices.extend(soil_best_practices)

    # General best practices for water efficiency
    best_practices.extend([
        "Use soil moisture sensors for precise irrigation scheduling",
        "Implement deficit irrigation during non-critical growth stages",
        "Schedule irrigation during early morning (4-7 AM) or late evening (6-9 PM)",
        "Regularly maintain and check irrigation system for leaks",
        "Consider rainwater harvesting to supplement irrigation supply",
        "Use crop residues as mulch to reduce evaporation",
        "Practice crop rotation to improve soil structure and water retention"
    ])

    # Irrigation scheduling tips
    scheduling_tips.extend([
        f"For {crop}: Critical irrigation stages are {', '.join(crop_info.get('critical_growth_stages', ['Not specified']))}",
        f"Recommended method: {crop_info.get('irrigation_method', 'Drip or furrow')}",
        f"Typical frequency: {crop_info.get('frequency', 'Every 5-7 days')}",
        f"Water sensitivity: {crop_info.get('water_sensitivity', 'Moderate')}",
        f"Soil efficiency factor: {efficiency * 100:.0f}% ({soil_type})"
    ])

    # Water saving estimate
    area_sqm = area_acres * 4046.856
    reference_efficiency = 0.60
    current_efficiency = efficiency

    if moisture < config["target"]:
        moisture_deficit = config["target"] - moisture
        net_water_depth = (moisture_deficit / 100) * config["root_depth"]
        current_water = (net_water_depth / current_efficiency) * area_sqm
        reference_water = (net_water_depth / reference_efficiency) * area_sqm
        savings = reference_water - current_water
        savings_pct = (savings / reference_water * 100) if reference_water > 0 else 0
    else:
        savings = 0
        savings_pct = 0

    return {
        "crop": crop,
        "soil_type": soil_type,
        "area_acres": area_acres,
        "current_moisture": moisture,
        "crop_config": {
            "trigger_threshold": config["trigger"],
            "target_moisture": config["target"],
            "root_depth_mm": config["root_depth"],
            "ideal_temperature": config["ideal_temperature"],
            "ideal_humidity": config["ideal_humidity"]
        },
        "recommendations": recommendations,
        "best_practices": best_practices,
        "scheduling_tips": scheduling_tips,
        "water_efficiency": {
            "current_soil_efficiency_pct": round(current_efficiency * 100, 1),
            "reference_efficiency_pct": round(reference_efficiency * 100, 1),
            "estimated_savings_per_irrigation_litres": round(max(0, savings), 2),
            "estimated_savings_percentage": round(savings_pct, 2)
        },
        "crop_info": crop_info
    }


# ==========================================
# COMPREHENSIVE PREDICTION API
# ==========================================

def get_comprehensive_prediction(
    db_path: str,
    field_id: int,
    prediction_days: int = 7
) -> Dict[str, Any]:
    """
    Get comprehensive prediction including irrigation forecast,
    crop recommendations, and historical trend analysis.
    """
    # Get irrigation predictions
    irrigation_prediction = predict_irrigation_requirements(db_path, field_id, prediction_days)

    if "error" in irrigation_prediction:
        return irrigation_prediction

    # Get current field data for recommendations
    conn = get_db_connection(db_path)
    field = conn.execute("SELECT * FROM fields WHERE id = ?", (field_id,)).fetchone()
    conn.close()

    if not field:
        return {"error": "Field not found"}

    field = dict(field)

    # Get crop-specific recommendations
    crop_recommendations = get_crop_recommendations(field)

    # Get historical trends
    trends = analyze_historical_trends(db_path, field_id, days=30)

    return {
        "field_id": field_id,
        "field_name": field["name"],
        "crop": field["crop"],
        "generated_at": datetime.now().isoformat(),
        "prediction_period_days": prediction_days,
        "irrigation_forecast": irrigation_prediction,
        "crop_recommendations": crop_recommendations,
        "historical_trends": trends,
        "action_items": _generate_action_items(irrigation_prediction, crop_recommendations)
    }


def _generate_action_items(
    irrigation_prediction: Dict,
    crop_recommendations: Dict
) -> List[Dict[str, Any]]:
    """Generate prioritized action items from predictions and recommendations."""
    actions = []

    # Immediate irrigation needs
    if irrigation_prediction.get("daily_predictions"):
        first_day = irrigation_prediction["daily_predictions"][0]
        if first_day["irrigation_needed"]:
            actions.append({
                "priority": "Critical" if first_day["priority"] == "Critical" else "High",
                "timeframe": "Today",
                "action": f"Irrigation required - {first_day['priority']} priority",
                "details": f"Estimated water: {first_day['estimated_water_litres']:.0f} L ({first_day['estimated_water_m3']:.2f} m³)",
                "category": "irrigation"
            })

    # Upcoming irrigation needs
    for pred in irrigation_prediction.get("daily_predictions", [])[1:4]:
        if pred["irrigation_needed"]:
            actions.append({
                "priority": pred["priority"],
                "timeframe": f"Day {pred['day']} ({pred['date']})",
                "action": f"Plan irrigation - {pred['priority']} priority",
                "details": f"Estimated water: {pred['estimated_water_litres']:.0f} L",
                "category": "irrigation"
            })

    # High priority crop recommendations
    for rec in crop_recommendations.get("recommendations", []):
        if rec["priority"] in ["High", "Critical"]:
            actions.append({
                "priority": rec["priority"],
                "timeframe": "Immediate" if rec["priority"] == "Critical" else "Within 24 hours",
                "action": rec["title"],
                "details": rec["message"],
                "category": "crop_management"
            })

    # Sort by priority
    priority_order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    actions.sort(key=lambda x: priority_order.get(x["priority"], 4))

    return actions[:10]  # Return top 10 action items


# ==========================================
# MULTI-FIELD PREDICTION SUMMARY
# ==========================================

def get_multi_field_prediction_summary(
    db_path: str,
    prediction_days: int = 7
) -> Dict[str, Any]:
    """
    Get prediction summary for all fields.
    """
    conn = get_db_connection(db_path)
    fields = conn.execute("SELECT id, name, crop FROM fields ORDER BY id").fetchall()
    conn.close()

    field_predictions = []
    total_water_needed = 0
    fields_needing_irrigation = 0

    for field in fields:
        pred = predict_irrigation_requirements(db_path, field["id"], prediction_days)
        if "error" not in pred:
            summary = pred["summary"]
            field_predictions.append({
                "field_id": field["id"],
                "field_name": field["name"],
                "crop": field["crop"],
                "irrigation_days": summary["irrigation_days"],
                "total_water_litres": summary["total_estimated_water_litres"],
                "max_priority": summary["max_priority"]
            })
            total_water_needed += summary["total_estimated_water_litres"]
            if summary["irrigation_days"] > 0:
                fields_needing_irrigation += 1

    return {
        "total_fields": len(fields),
        "fields_needing_irrigation": fields_needing_irrigation,
        "total_estimated_water_litres": round(total_water_needed, 2),
        "total_estimated_water_m3": round(total_water_needed / 1000, 3),
        "prediction_period_days": prediction_days,
        "field_predictions": field_predictions,
        "generated_at": datetime.now().isoformat()
    }