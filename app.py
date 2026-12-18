"""SmartFarm Flask API for the Netlify voice dashboard."""

import hmac
import os
from flask import Flask, g, jsonify, request
from flask_cors import CORS
from sqlalchemy import text
from database import Session
from models import Field, Sensor
from services import farm
from services.anomaly import detect_anomalies
from services.prediction import (
    predict_irrigation_schedule,
    predict_water_requirements,
    get_crop_recommendations,
    analyze_historical_patterns,
)

app = Flask(__name__)
CORS(
    app,
    resources={r"/api/.*": {"origins": "*"}},
    allow_headers=["Authorization", "Content-Type"],
)
key = os.environ["BACKEND_API_KEY"]
if not key:
    raise ValueError("BACKEND_API_KEY is required")


@app.before_request
def authenticate():
    if request.method == "OPTIONS":
        return "", 204
    if request.path not in ("/", "/health"):
        auth = request.authorization
        if (
            not auth
            or auth.type != "basic"
            or auth.username != "admin"
            or not hmac.compare_digest((auth.password or "").encode(), key.encode())
        ):
            return {"error": "Invalid username or password."}, 401
    g.db = Session()


@app.teardown_request
def close_db(error):
    if "db" in g:
        g.db.close()


@app.get("/")
def home():
    return {"name": "SmartFarm", "health": "/health"}


@app.get("/health")
def health():
    g.db.execute(text("SELECT 1 FROM agri.fields LIMIT 1"))
    return {"status": "healthy"}


@app.get("/api/dashboard")
def dashboard_data():
    return farm.dashboard(g.db)


@app.get("/api/fields")
def get_fields():
    return jsonify(dashboard_data()["fields"])


@app.route("/api/fields", methods=["POST"])
def add_field():

    data = request.get_json(silent=True) or {}

    if not isinstance(data, dict):
        return {"error": "Expected field details"}, 400
    name = str(data.get("name", "")).strip()

    crop = str(data.get("crop", "")).strip()

    area = data.get("area")

    if not name or not crop:
        return jsonify({"error": "Field name and crop are required"}), 400

    try:
        area = float(area)

        if not 0 < area <= 100000:
            raise ValueError()

    except (TypeError, ValueError):
        return jsonify({"error": "Enter a valid field area"}), 400

    soil_type = str(data.get("soil_type", "Loamy")).strip()

    if len(name) > 100 or len(crop) > 50 or len(soil_type) > 50:
        return {"error": "Field information is too long"}, 400
    field = Field(
        name=name,
        location="Unknown",
        crop_type=crop.lower(),
        area_hectares=area * farm.ACRE,
        soil_type=soil_type,
    )
    field.sensors = [Sensor(name=k, sensor_type=k) for k in farm.UNITS]
    g.db.add(field)
    g.db.flush()
    farm.simulate(g.db, field)
    field_id = field.id
    g.db.commit()
    return {"message": "Field added successfully", "id": field_id}, 201


@app.delete("/api/fields/<int:field_id>")
def delete_field(field_id):
    field = g.db.query(Field).filter_by(id=field_id, is_active=True).first()
    if not field:
        return {"error": "Field not found"}, 404
    field.is_active = False
    g.db.commit()
    return {"message": "Field archived"}


@app.post("/api/simulate")
def simulate_sensors():
    return farm.refresh(g.db)


def limit():
    return max(1, min(500, request.args.get("limit", 100, type=int)))


@app.get("/api/history/<int:field_id>")
def get_history(field_id):
    return jsonify(farm.history(field_id, limit(), g.db))


@app.get("/api/irrigation/<int:field_id>")
def irrigation_analysis(field_id):
    return farm.irrigation(field_id, g.db) or ({"error": "Field not found"}, 404)


@app.get("/api/anomalies")
def get_anomalies():
    return dashboard_data()["anomalies"]


@app.get("/api/anomalies/<int:field_id>")
def get_field_anomalies(field_id):
    field = g.db.query(Field).filter_by(id=field_id, is_active=True).first()
    data = farm.field_data(g.db, field) if field else None
    return detect_anomalies(data) if data else ({"error": "Field not found"}, 404)


@app.get("/api/alerts/history")
def get_alert_history():
    return farm.history_alerts(
        g.db,
        request.args.get("field_id", "all"),
        request.args.get("severity", "all"),
        request.args.get("parameter", "all"),
        limit(),
    )


@app.get("/api/alerts/statistics")
def get_alert_statistics():
    return farm.statistics(g.db)


@app.route("/api/predict/irrigation/<int:field_id>", methods=["GET"])
def predict_irrigation(field_id):

    days = request.args.get("days", 7, type=int)
    days = max(1, min(days, 30))

    result = predict_irrigation_schedule(field_id, days)

    if "error" in result:
        return jsonify(result), 404

    return jsonify(result)


@app.route("/api/predict/water/<int:field_id>", methods=["GET"])
def predict_water(field_id):

    period = request.args.get("period", 30, type=int)
    period = max(1, min(period, 365))

    result = predict_water_requirements(field_id, period)

    if "error" in result:
        return jsonify(result), 404

    return jsonify(result)


@app.route("/api/predict/recommendations/<int:field_id>", methods=["GET"])
def get_recommendations(field_id):

    result = get_crop_recommendations(field_id)

    if "error" in result:
        return jsonify(result), 404

    return jsonify(result)


@app.route("/api/predict/patterns/<int:field_id>", methods=["GET"])
def get_patterns(field_id):

    days = request.args.get("days", 60, type=int)
    days = max(7, min(days, 365))

    result = analyze_historical_patterns(field_id, days)

    if "error" in result:
        return jsonify(result), 404

    return jsonify(result)


# ==========================================
# PHASE 6: ALL FIELDS PREDICTION SUMMARY
# ==========================================


@app.route("/api/predict/summary", methods=["GET"])
def predict_summary():

    fields = farm.dashboard(g.db)["fields"]

    if not fields:
        return jsonify(
            {
                "total_fields": 0,
                "fields_requiring_irrigation_soon": 0,
                "total_predicted_water_litres": 0,
                "fields": [],
            }
        )

    summary_fields = []
    total_water = 0
    fields_needing_soon = 0

    for field in fields:
        field_dict = dict(field)
        prediction = predict_irrigation_schedule(field_dict["id"], 7)

        if "error" not in prediction:
            summary = prediction.get("summary", {})
            next_irrigation = prediction.get("summary", {}).get(
                "next_irrigation_in_days"
            )

            field_summary = {
                "field_id": field_dict["id"],
                "field_name": field_dict["name"],
                "crop": field_dict["crop"],
                "current_moisture": field_dict["moisture"],
                "trigger_threshold": prediction.get("trigger_threshold"),
                "next_irrigation_in_days": next_irrigation,
                "predicted_events_7_days": summary.get("total_irrigation_events", 0),
                "predicted_water_litres_7_days": summary.get("total_water_litres", 0),
            }

            summary_fields.append(field_summary)
            total_water += summary.get("total_water_litres", 0)

            if next_irrigation is not None and next_irrigation <= 3:
                fields_needing_soon += 1

    return jsonify(
        {
            "total_fields": len(summary_fields),
            "fields_requiring_irrigation_soon": fields_needing_soon,
            "total_predicted_water_litres": round(total_water, 1),
            "total_predicted_water_m3": round(total_water / 1000, 2),
            "fields": summary_fields,
        }
    )


# ==========================================

if __name__ == "__main__":
    app.run(port=int(os.getenv("PORT", "5000")))
