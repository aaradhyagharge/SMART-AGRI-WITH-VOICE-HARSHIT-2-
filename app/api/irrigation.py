"""Irrigation management API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from app.database import get_db
from app.schemas import (
    IrrigationEventCreate, IrrigationEventUpdate, IrrigationEventResponse,
    IrrigationPrediction, CropWaterRequirement, IrrigationStatus
)
from app.services.irrigation_service import IrrigationService

router = APIRouter(prefix="/irrigation", tags=["Irrigation"])


@router.post("/events", response_model=IrrigationEventResponse, status_code=201)
def create_irrigation_event(event_data: IrrigationEventCreate, db: Session = Depends(get_db)):
    """Record a new irrigation event"""
    service = IrrigationService(db)
    return service.create_irrigation_event(event_data)


@router.get("/events", response_model=List[IrrigationEventResponse])
def get_irrigation_events(
    field_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    days: int = Query(30, ge=1, le=365),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """Get irrigation events"""
    service = IrrigationService(db)
    start_time = datetime.utcnow() - timedelta(days=days)
    return service.get_irrigation_events(
        field_id=field_id,
        status=status,
        start_time=start_time,
        skip=skip,
        limit=limit
    )


@router.get("/events/{event_id}", response_model=IrrigationEventResponse)
def get_irrigation_event(event_id: int, db: Session = Depends(get_db)):
    """Get a specific irrigation event"""
    service = IrrigationService(db)
    event = service.db.query(service.db.query.__self__.entity).filter(service.db.query.__self__.entity.id == event_id).first() if False else service.db.query(service.db.query.__self__.__class__.__bases__[0].__subclasses__()[0]).filter(False)  # Placeholder
    # Simpler approach:
    from app.models import IrrigationEvent
    event = db.query(IrrigationEvent).filter(IrrigationEvent.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Irrigation event not found")
    return event


@router.put("/events/{event_id}", response_model=IrrigationEventResponse)
def update_irrigation_event(event_id: int, event_data: IrrigationEventUpdate, db: Session = Depends(get_db)):
    """Update an irrigation event"""
    service = IrrigationService(db)
    event = service.update_irrigation_event(event_id, event_data)
    if not event:
        raise HTTPException(status_code=404, detail="Irrigation event not found")
    return event


@router.get("/events/field/{field_id}/total")
def get_total_irrigation(field_id: int, days: int = Query(30, ge=1, le=365), db: Session = Depends(get_db)):
    """Get total irrigation applied to a field in the last N days"""
    service = IrrigationService(db)
    total = service.get_total_irrigation(field_id, days)
    return {"field_id": field_id, "days": days, "total_mm": round(total, 2)}


@router.get("/events/field/{field_id}/efficiency")
def get_irrigation_efficiency(field_id: int, days: int = Query(30, ge=1, le=365), db: Session = Depends(get_db)):
    """Analyze irrigation efficiency for a field"""
    service = IrrigationService(db)
    return service.get_irrigation_efficiency(field_id, days)


@router.get("/prediction/field/{field_id}", response_model=IrrigationPrediction)
def get_irrigation_prediction(
    field_id: int,
    days_ahead: int = Query(7, ge=1, le=30),
    db: Session = Depends(get_db)
):
    """Get irrigation prediction for a field"""
    service = IrrigationService(db)
    return service.predict_irrigation_schedule(field_id, days_ahead)


@router.get("/water-requirement/field/{field_id}", response_model=CropWaterRequirement)
def get_water_requirement(field_id: int, db: Session = Depends(get_db)):
    """Calculate crop water requirement for a field"""
    service = IrrigationService(db)
    return service.calculate_water_requirement(field_id)


@router.post("/events/field/{field_id}/schedule")
def schedule_irrigation(
    field_id: int,
    water_amount_mm: float = Query(..., ge=0),
    duration_minutes: Optional[int] = Query(None, ge=0),
    trigger_reason: str = "scheduled",
    db: Session = Depends(get_db)
):
    """Schedule a new irrigation event"""
    service = IrrigationService(db)

    # Get current soil moisture for reference
    from app.services.sensor_service import SensorService
    sensor_service = SensorService(db)
    latest = sensor_service.get_latest_reading(field_id, "soil_moisture")

    event_data = IrrigationEventCreate(
        field_id=field_id,
        event_type="scheduled",
        water_amount_mm=water_amount_mm,
        duration_minutes=duration_minutes,
        trigger_reason=trigger_reason,
        soil_moisture_before=latest.value if latest else None
    )

    event = service.create_irrigation_event(event_data)
    return {"message": "Irrigation scheduled", "event": event}