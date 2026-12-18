
# ==========================================
# SMART IRRIGATION DECISION ENGINE
# PHASE 5
# ==========================================

CROP_CONFIG = {
    "Wheat": {
        "trigger": 30,
        "target": 42,
        "root_depth": 600,
        "ideal_temperature": 25,
        "ideal_humidity": 55
    },
    "Rice": {
        "trigger": 45,
        "target": 55,
        "root_depth": 300,
        "ideal_temperature": 30,
        "ideal_humidity": 75
    },
    "Tomato": {
        "trigger": 35,
        "target": 45,
        "root_depth": 400,
        "ideal_temperature": 25,
        "ideal_humidity": 65
    },
    "Cotton": {
        "trigger": 30,
        "target": 42,
        "root_depth": 600,
        "ideal_temperature": 30,
        "ideal_humidity": 55
    },
    "Sugarcane": {
        "trigger": 40,
        "target": 50,
        "root_depth": 600,
        "ideal_temperature": 30,
        "ideal_humidity": 70
    },
    "Maize": {
        "trigger": 30,
        "target": 42,
        "root_depth": 500,
        "ideal_temperature": 28,
        "ideal_humidity": 60
    }
}


SOIL_EFFICIENCY = {
    "Loamy": 0.85,
    "Clay": 0.75,
    "Sandy": 0.70,
    "Black Soil": 0.80,
    "Red Soil": 0.75
}


DEFAULT_CONFIG = {
    "trigger": 30,
    "target": 42,
    "root_depth": 400,
    "ideal_temperature": 28,
    "ideal_humidity": 60
}


# ==========================================
# ENVIRONMENTAL WATER DEMAND
# ==========================================

def calculate_environmental_factor(
    temperature,
    humidity,
    config
):

    temperature_difference = (
        temperature - config["ideal_temperature"]
    )

    humidity_difference = (
        config["ideal_humidity"] - humidity
    )

    temperature_factor = max(
        0,
        temperature_difference
    ) * 0.02

    humidity_factor = max(
        0,
        humidity_difference
    ) * 0.005

    environmental_factor = (
        1 + temperature_factor + humidity_factor
    )

    return min(1.30, environmental_factor)


# ==========================================
# IRRIGATION PRIORITY
# ==========================================

def calculate_priority(moisture, trigger):

    deficit = max(0, trigger - moisture)

    if deficit >= 15:
        return "Critical"

    elif deficit >= 8:
        return "High"

    elif deficit > 0:
        return "Moderate"

    return "Low"


# ==========================================
# MAIN IRRIGATION CALCULATION
# ==========================================

def calculate_irrigation(field):

    field = dict(field)

    crop = field["crop"]

    config = CROP_CONFIG.get(
        crop,
        DEFAULT_CONFIG
    )

    moisture = float(field["moisture"])

    rainfall = max(
        0,
        float(field.get("rainfall", 0))
    )

    temperature = float(
        field.get("temperature", 28)
    )

    humidity = float(
        field.get("humidity", 60)
    )

    area_acres = float(field["area"])

    soil = field.get("soil_type", "Loamy")

    efficiency = SOIL_EFFICIENCY.get(
        soil,
        0.75
    )

    trigger = config["trigger"]
    target = config["target"]
    root_depth = config["root_depth"]

    area_square_metres = (
        area_acres * 4046.856
    )

    reasons = []
    recommendations = []

    # ======================================
    # ENVIRONMENTAL ADJUSTMENTS
    # ======================================

    environmental_factor = (
        calculate_environmental_factor(
            temperature,
            humidity,
            config
        )
    )

    if temperature > config["ideal_temperature"]:

        reasons.append(
            "Temperature is above the configured "
            "crop reference temperature."
        )

        recommendations.append(
            "Monitor soil moisture more frequently "
            "during hot conditions."
        )

    if humidity < config["ideal_humidity"]:

        reasons.append(
            "Humidity is below the configured "
            "crop reference humidity."
        )

        recommendations.append(
            "Monitor increased evaporative water loss."
        )

    # Adjust irrigation trigger by up to 3
    # percentage points under environmental stress.

    adjusted_trigger = min(
        target,
        trigger + (environmental_factor - 1) * 10
    )

    # Rainfall is already reflected in the current
    # simulated soil moisture reading.
    # Do not subtract it again from the soil deficit.

    effective_rainfall = rainfall * 0.80

    if rainfall > 0:

        reasons.append(
            f"Recent rainfall reading: {rainfall} mm."
        )

        recommendations.append(
            "Recheck soil moisture after rainfall "
            "before applying additional water."
        )

    # ======================================
    # SOIL MOISTURE DEFICIT
    # ======================================

    moisture_deficit = max(
        0,
        target - moisture
    )

    net_deficit_mm = (
        moisture_deficit / 100
    ) * root_depth

    irrigation_required = (
        moisture < adjusted_trigger
        and net_deficit_mm > 0
    )

    priority = calculate_priority(
        moisture,
        adjusted_trigger
    )

    # ======================================
    # OVER-IRRIGATION PREVENTION
    # ======================================

    over_irrigation_risk = (
        moisture >= target
    )

    if over_irrigation_risk:

        irrigation_required = False

        priority = "Low"

        reasons.append(
            "Soil moisture is already at or above "
            "the configured target."
        )

        recommendations.append(
            "Avoid additional irrigation to reduce "
            "the risk of excessive soil moisture."
        )

    # ======================================
    # WATER REQUIREMENT CALCULATION
    # ======================================

    net_water_depth = 0
    gross_water_depth = 0
    water_litres = 0
    water_cubic_metres = 0

    if irrigation_required:

        net_water_depth = net_deficit_mm

        gross_water_depth = (
            net_water_depth / efficiency
        )

        water_litres = (
            gross_water_depth * area_square_metres
        )

        water_cubic_metres = (
            water_litres / 1000
        )

        reasons.append(
            f"Soil moisture is {moisture}%, below "
            f"the adjusted irrigation threshold of "
            f"{adjusted_trigger:.1f}%."
        )

        recommendations.append(
            "Apply the estimated water requirement "
            "in controlled stages and verify soil "
            "moisture before continuing."
        )

    else:

        priority = "Low"

        reasons.append(
            "Immediate irrigation is not required "
            "under the configured decision rules."
        )

        recommendations.append(
            "Continue monitoring environmental conditions."
        )

    # ======================================
    # ESTIMATED IRRIGATION DURATION
    # ======================================

    # Optional total irrigation system flow rate.
    # Duration is unavailable until a flow rate
    # is supplied for the field.

    flow_rate_lpm = float(
        field.get("flow_rate_lpm") or 0
    )

    irrigation_duration_minutes = None
    irrigation_duration_hours = None

    if flow_rate_lpm > 0:

        irrigation_duration_minutes = (
            water_litres / flow_rate_lpm
        )

        irrigation_duration_hours = (
            irrigation_duration_minutes / 60
        )

    # ======================================
    # ESTIMATED WATER SAVINGS
    # ======================================

    # Compare against a hypothetical irrigation
    # system operating at 60% efficiency.

    reference_efficiency = 0.60

    reference_water_litres = (
        net_water_depth / reference_efficiency
    ) * area_square_metres

    estimated_water_savings = max(
        0,
        reference_water_litres - water_litres
    )

    water_saving_percentage = 0

    if reference_water_litres > 0:

        water_saving_percentage = (
            estimated_water_savings
            / reference_water_litres
        ) * 100

    # ======================================
    # FINAL RESPONSE
    # ======================================

    return {

        # Existing response fields

        "field_name": field["name"],

        "crop": crop,

        "status": (
            "Required"
            if irrigation_required
            else "Not Required"
        ),

        "soil_moisture": moisture,

        "trigger_threshold": round(
            adjusted_trigger, 2
        ),

        "target_moisture": target,

        "effective_rainfall_mm": round(
            effective_rainfall, 2
        ),

        "net_water_depth_mm": round(
            net_water_depth, 2
        ),

        "gross_water_depth_mm": round(
            gross_water_depth, 2
        ),

        "water_litres": round(
            water_litres, 2
        ),

        "water_cubic_metres": round(
            water_cubic_metres, 2
        ),

        "reason": " ".join(reasons),

        "recommendation": " ".join(
            recommendations
        ),

        # Phase 5 response fields

        "soil_type": soil,

        "temperature": temperature,

        "humidity": humidity,

        "rainfall": rainfall,

        "area_acres": area_acres,

        "area_square_metres": round(
            area_square_metres, 2
        ),

        "base_trigger_threshold": trigger,

        "adjusted_trigger_threshold": round(
            adjusted_trigger, 2
        ),

        "root_depth_mm": root_depth,

        "moisture_deficit": round(
            moisture_deficit, 2
        ),

        "irrigation_priority": priority,

        "environmental_factor": round(
            environmental_factor, 3
        ),

        "irrigation_efficiency": round(
            efficiency * 100, 2
        ),

        "over_irrigation_risk": (
            over_irrigation_risk
        ),

        "flow_rate_lpm": (
            flow_rate_lpm
            if flow_rate_lpm > 0
            else None
        ),

        "irrigation_duration_minutes": (
            round(irrigation_duration_minutes, 2)
            if irrigation_duration_minutes is not None
            else None
        ),

        "irrigation_duration_hours": (
            round(irrigation_duration_hours, 2)
            if irrigation_duration_hours is not None
            else None
        ),

        "reference_efficiency_percentage": 60,

        "estimated_water_savings_litres": round(
            estimated_water_savings, 2
        ),

        "water_saving_percentage": round(
            water_saving_percentage, 2
        ),

        "decision_factors": reasons,

        "recommendations": recommendations
    }
