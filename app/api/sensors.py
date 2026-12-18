"""Sensor management API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from app.database import get_db
from app.models import Sensor, SensorReading
from app.schemas import (
    SensorCreate, SensorUpdate, SensorResponse,
    SensorReadingCreate, SensorReadingResponse, SensorReadingBulkCreate,
    TimeSeriesData
)
from app.services.sensor_service import SensorService
from app.services.prediction_service import PredictionService

router = APIRouter(prefix="/sensors", tags=["Sensors"])


@router.post("/", response_model=SensorResponse, status_code=201)
def create_sensor(sensor_data: SensorCreate, db: Session = Depends(get_db)):
    """Create a new sensor"""
    service = SensorService(db)
    # Verify field exists
    field = service.get_field(sensor_data.field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")
    return service.create_sensor(sensor_data)


@router.get("/field/{field_id}", response_model=List[SensorResponse])
def get_sensors_by_field(
    field_id: int,
    active_only: bool = Query(True),
    db: Session = Depends(get_db)
):
    """Get all sensors for a field"""
    service = SensorService(db)
    field = service.get_field(field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")
    return service.get_sensors_by_field(field_id, active_only)


@router.get("/field/{field_id}/type/{sensor_type}", response_model=List[SensorResponse])
def get_sensors_by_type(
    field_id: int,
    sensor_type: str,
    active_only: bool = Query(True),
    db: Session = Depends(get_db)
):
    """Get sensors of a specific type for a field"""
    service = SensorService(db)
    field = service.get_field(field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")
    return service.get_sensors_by_type(field_id, sensor_type, active_only)


@router.get("/{sensor_id}", response_model=SensorResponse)
def get_sensor(sensor_id: int, db: Session = Depends(get_db)):
    """Get a specific sensor by ID"""
    service = SensorService(db)
    sensor = service.get_sensor(sensor_id)
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")
    return sensor


@router.put("/{sensor_id}", response_model=SensorResponse)
def update_sensor(sensor_id: int, sensor_data: SensorUpdate, db: Session = Depends(get_db)):
    """Update a sensor"""
    service = SensorService(db)
    sensor = service.update_sensor(sensor_id, sensor_data)
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")
    return sensor


@router.delete("/{sensor_id}", status_code=204)
def delete_sensor(sensor_id: int, db: Session = Depends(get_db)):
    """Delete a sensor"""
    service = SensorService(db)
    success = service.delete_sensor(sensor_id)
    if not success:
        raise HTTPException(status_code=404, detail="Sensor not found")


# Sensor Reading endpoints
@router.post("/readings", response_model=SensorReadingResponse, status_code=201)
def create_reading(reading_data: SensorReadingCreate, db: Session = Depends(get_db)):
    """Create a new sensor reading"""
    service = SensorService(db)
    # Verify field and sensor exist
    field = service.get_field(reading_data.field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")
    sensor = service.get_sensor(reading_data.sensor_id)
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")
    if sensor.field_id != reading_data.field_id:
        raise HTTPException(status_code=400, detail="Sensor does not belong to the specified field")
    return service.create_reading(reading_data)


@router.post("/readings/bulk", response_model=List[SensorReadingResponse], status_code=201)
def create_bulk_readings(bulk_data: SensorReadingBulkCreate, db: Session = Depends(get_db)):
    """Create multiple sensor readings at once"""
    service = SensorService(db)
    return service.create_bulk_readings(bulk_data)


@router.get("/readings/field/{field_id}", response_model=List[SensorReadingResponse])
def get_field_readings(
    field_id: int,
    sensor_type: Optional[str] = Query(None),
    hours: int = Query(24, ge=1, le=8760),  # Max 1 year
    limit: int = Query(1000, ge=1, le=10000),
    db: Session = Depends(get_db)
):
    """Get sensor readings for a field"""
    service = SensorService(db)
    field = service.get_field(field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=hours)

    return service.get_readings(
        field_id=field_id,
        sensor_type=sensor_type,
        start_time=start_time,
        end_time=end_time,
        limit=limit
    )


@router.get("/readings/field/{field_id}/latest")
def get_latest_readings(field_id: int, db: Session = Depends(get_db)):
    """Get latest reading for each sensor type in a field"""
    service = SensorService(db)
    field = service.get_field(field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")
    readings = service.get_latest_readings_by_field(field_id)
    return {
        k: {
            "value": v.value if v else None,
            "unit": v.unit if v else "",
            "timestamp": v.timestamp.isoformat() if v else None,
            "sensor_id": v.sensor_id if v else None
        }
        for k, v in readings.items()
    }


@router.get("/readings/field/{field_id}/timeseries", response_model=TimeSeriesData)
def get_time_series(
    field_id: int,
    sensor_type: str,
    hours: int = Query(24, ge=1, le=8760),
    max_points: int = Query(500, ge=10, le=5000),
    db: Session = Depends(get_db)
):
    """Get time series data for charting"""
    service = SensorService(db)
    field = service.get_field(field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    data = service.get_readings_time_series(field_id, sensor_type, hours, max_points)
    return TimeSeriesData(
        field_id=field_id,
        sensor_type=sensor_type,
        timestamps=data["timestamps"],
        values=data["values"],
        unit=data["unit"]
    )


@router.get("/readings/field/{field_id}/prediction")
def get_soil_moisture_prediction(
    field_id: int,
    hours_ahead: int = Query(24, ge=1, le=168),
    db: Session = Depends(get_db)
):
    """Get ML-based soil moisture prediction"""
    service = SensorService(db)
    field = service.get_field(field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    pred_service = PredictionService(db)
    return pred_service.predict_soil_moisture(field_id, hours_ahead)


@router.get("/readings/field/{field_id}/historical-analysis")
def get_historical_analysis(
    field_id: int,
    sensor_type: str,
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db)
):
    """Get statistical analysis of historical sensor data"""
    service = SensorService(db)
    field = service.get_field(field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    pred_service = PredictionService(db)
    return pred_service.analyze_historical_data(field_id, sensor_type, days)


@router.post("/field/{field_id}/train-model")
def train_prediction_model(
    field_id: int,
    target_sensor: str = "soil_moisture",
    model_type: str = "random_forest",
    db: Session = Depends(get_db)
):
    """Train a prediction model for a field"""
    service = SensorService(db)
    field = service.get_field(field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    pred_service = PredictionService(db)
    return pred_service.train_model(field_id, target_sensor, model_type)