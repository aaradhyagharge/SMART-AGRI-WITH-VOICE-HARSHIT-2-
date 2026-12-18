"""Dashboard and analytics API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from app.database import get_db
from app.models import IrrigationEvent, Field, Sensor, SensorReading, Alert, AlertSeverity
from app.schemas import IrrigationStatus, DashboardData, FieldSummary, TimeSeriesData, HistoricalAnalysis
from app.services.sensor_service import SensorService
from app.services.prediction_service import PredictionService
from app.services.irrigation_service import IrrigationService
from app.services.alert_service import AlertService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/", response_model=DashboardData)
def get_dashboard_data(db: Session = Depends(get_db)):
    """Get complete dashboard data for all fields"""
    sensor_service = SensorService(db)
    alert_service = AlertService(db)

    fields = sensor_service.get_fields(active_only=True)
    alert_counts = alert_service.get_alert_counts_by_field()

    field_summaries = []
    for field in fields:
        latest_readings = sensor_service.get_latest_readings_by_field(field.id)
        active_alerts = alert_counts.get(field.id, {"total": 0})

        # Determine status for each parameter
        soil_moisture_status = _get_parameter_status(
            latest_readings.get("soil_moisture").value if latest_readings.get("soil_moisture") else None,
            "soil_moisture"
        )
        temperature_status = _get_parameter_status(
            latest_readings.get("temperature").value if latest_readings.get("temperature") else None,
            "temperature"
        )
        humidity_status = _get_parameter_status(
            latest_readings.get("humidity").value if latest_readings.get("humidity") else None,
            "humidity"
        )

        # Get last irrigation
        last_irrigation = db.query(IrrigationEvent).filter(
            IrrigationEvent.field_id == field.id,
            IrrigationEvent.status == IrrigationStatus.COMPLETED
        ).order_by(IrrigationEvent.completed_at.desc()).first()

        field_summaries.append(FieldSummary(
            field_id=field.id,
            field_name=field.name,
            crop_type=field.crop_type or "wheat",
            latest_readings={
                "soil_moisture": latest_readings.get("soil_moisture").value if latest_readings.get("soil_moisture") else None,
                "temperature": latest_readings.get("temperature").value if latest_readings.get("temperature") else None,
                "humidity": latest_readings.get("humidity").value if latest_readings.get("humidity") else None,
                "rainfall": latest_readings.get("rainfall").value if latest_readings.get("rainfall") else None
            },
            active_alerts_count=active_alerts.get("total", 0),
            last_irrigation=last_irrigation.completed_at if last_irrigation else None,
            soil_moisture_status=soil_moisture_status,
            temperature_status=temperature_status,
            humidity_status=humidity_status
        ))

    total_active_alerts = sum(ac.get("total", 0) for ac in alert_counts.values())

    return DashboardData(
        fields=field_summaries,
        total_fields=len(fields),
        active_alerts=total_active_alerts,
        last_updated=datetime.utcnow()
    )


@router.get("/field/{field_id}", response_model=FieldSummary)
def get_field_dashboard(field_id: int, db: Session = Depends(get_db)):
    """Get dashboard data for a specific field"""
    sensor_service = SensorService(db)
    alert_service = AlertService(db)

    field = sensor_service.get_field(field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    latest_readings = sensor_service.get_latest_readings_by_field(field_id)
    alert_counts = alert_service.get_alert_counts_by_field().get(field_id, {"total": 0})

    soil_moisture_status = _get_parameter_status(
        latest_readings.get("soil_moisture").value if latest_readings.get("soil_moisture") else None,
        "soil_moisture"
    )
    temperature_status = _get_parameter_status(
        latest_readings.get("temperature").value if latest_readings.get("temperature") else None,
        "temperature"
    )
    humidity_status = _get_parameter_status(
        latest_readings.get("humidity").value if latest_readings.get("humidity") else None,
        "humidity"
    )

    last_irrigation = db.query(IrrigationEvent).filter(
        IrrigationEvent.field_id == field_id,
        IrrigationEvent.status == IrrigationStatus.COMPLETED
    ).order_by(IrrigationEvent.completed_at.desc()).first()

    return FieldSummary(
        field_id=field.id,
        field_name=field.name,
        crop_type=field.crop_type or "wheat",
        latest_readings={
            "soil_moisture": latest_readings.get("soil_moisture").value if latest_readings.get("soil_moisture") else None,
            "temperature": latest_readings.get("temperature").value if latest_readings.get("temperature") else None,
            "humidity": latest_readings.get("humidity").value if latest_readings.get("humidity") else None,
            "rainfall": latest_readings.get("rainfall").value if latest_readings.get("rainfall") else None
        },
        active_alerts_count=alert_counts.get("total", 0),
        last_irrigation=last_irrigation.completed_at if last_irrigation else None,
        soil_moisture_status=soil_moisture_status,
        temperature_status=temperature_status,
        humidity_status=humidity_status
    )


@router.get("/field/{field_id}/timeseries/{sensor_type}", response_model=TimeSeriesData)
def get_field_timeseries(
    field_id: int,
    sensor_type: str,
    hours: int = Query(24, ge=1, le=8760),
    max_points: int = Query(500, ge=10, le=5000),
    db: Session = Depends(get_db)
):
    """Get time series data for a field sensor"""
    pred_service = PredictionService(db)
    return pred_service.get_time_series_data(field_id, sensor_type, hours, max_points)


@router.get("/field/{field_id}/historical/{sensor_type}", response_model=HistoricalAnalysis)
def get_field_historical(
    field_id: int,
    sensor_type: str,
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db)
):
    """Get historical analysis for a field sensor"""
    pred_service = PredictionService(db)
    return pred_service.analyze_historical_data(field_id, sensor_type, days)


@router.get("/compare")
def compare_fields(
    field_ids: List[int] = Query(...),
    sensor_type: str = Query("soil_moisture"),
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db)
):
    """Compare sensor readings across multiple fields"""
    pred_service = PredictionService(db)
    return pred_service.compare_fields(field_ids, sensor_type, days)


@router.get("/field/{field_id}/recommendations")
def get_field_recommendations(field_id: int, db: Session = Depends(get_db)):
    """Get crop-specific recommendations for a field"""
    pred_service = PredictionService(db)
    return pred_service.get_crop_recommendations(field_id)


@router.get("/field/{field_id}/irrigation-prediction")
def get_field_irrigation_prediction(
    field_id: int,
    days_ahead: int = Query(7, ge=1, le=30),
    db: Session = Depends(get_db)
):
    """Get irrigation prediction for a field"""
    irrigation_service = IrrigationService(db)
    return irrigation_service.predict_irrigation_schedule(field_id, days_ahead)


@router.get("/field/{field_id}/water-requirement")
def get_field_water_requirement(field_id: int, db: Session = Depends(get_db)):
    """Get crop water requirement for a field"""
    irrigation_service = IrrigationService(db)
    return irrigation_service.calculate_water_requirement(field_id)


@router.get("/statistics")
def get_system_statistics(db: Session = Depends(get_db)):
    """Get overall system statistics"""
    total_fields = db.query(Field).filter(Field.is_active == True).count()
    total_sensors = db.query(Sensor).filter(Sensor.is_active == True).count()

    # Recent readings count (last 24 hours)
    recent_readings = db.query(SensorReading).filter(
        SensorReading.timestamp >= datetime.utcnow() - timedelta(hours=24)
    ).count()

    # Active alerts
    active_alerts = db.query(Alert).filter(Alert.is_resolved == False).count()
    critical_alerts = db.query(Alert).filter(
        Alert.is_resolved == False,
        Alert.severity == AlertSeverity.CRITICAL
    ).count()

    # Irrigation events (last 30 days)
    irrigation_events = db.query(IrrigationEvent).filter(
        IrrigationEvent.created_at >= datetime.utcnow() - timedelta(days=30)
    ).count()

    return {
        "total_fields": total_fields,
        "total_active_sensors": total_sensors,
        "pending_events": db.query(IrrigationEvent).filter(IrrigationEvent.status == "pending").count(),
        "readings_last_24h": recent_readings,
        "active_alerts": active_alerts,
        "critical_alerts": critical_alerts,
        "irrigation_events_last_30d": irrigation_events,
        "timestamp": datetime.utcnow().isoformat()
    }


def _get_parameter_status(value: Optional[float], parameter: str) -> str:
    """Determine parameter status based on thresholds"""
    if value is None:
        return "unknown"

    thresholds = {
        "soil_moisture": {"critical_low": 10, "low": 20, "high": 80, "critical_high": 90},
        "temperature": {"critical_low": 5, "low": 10, "high": 35, "critical_high": 40},
        "humidity": {"critical_low": 20, "low": 30, "high": 85, "critical_high": 95},
    }

    t = thresholds.get(parameter, {})
    if value <= t.get("critical_low", 0):
        return "critical_low"
    elif value <= t.get("low", 0):
        return "low"
    elif value >= t.get("critical_high", 100):
        return "critical_high"
    elif value >= t.get("high", 100):
        return "high"
    else:
        return "optimal"