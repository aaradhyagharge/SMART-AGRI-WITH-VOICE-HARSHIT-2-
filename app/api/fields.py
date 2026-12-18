"""Field management API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.database import get_db
from app.models import Field
from app.schemas import FieldCreate, FieldUpdate, FieldResponse
from app.services.sensor_service import SensorService

router = APIRouter(prefix="/fields", tags=["Fields"])


@router.post("/", response_model=FieldResponse, status_code=201)
def create_field(field_data: FieldCreate, db: Session = Depends(get_db)):
    """Create a new field"""
    service = SensorService(db)
    field = service.create_field(field_data.model_dump())
    return field


@router.get("/", response_model=List[FieldResponse])
def get_fields(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    active_only: bool = Query(True),
    db: Session = Depends(get_db)
):
    """Get all fields"""
    service = SensorService(db)
    return service.get_fields(skip=skip, limit=limit, active_only=active_only)


@router.get("/{field_id}", response_model=FieldResponse)
def get_field(field_id: int, db: Session = Depends(get_db)):
    """Get a specific field by ID"""
    service = SensorService(db)
    field = service.get_field(field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")
    return field


@router.get("/{field_id}/summary")
def get_field_summary(field_id: int, db: Session = Depends(get_db)):
    """Get comprehensive field summary with latest readings"""
    service = SensorService(db)
    field = service.get_field(field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")
    return service.get_field_summary(field_id)


@router.put("/{field_id}", response_model=FieldResponse)
def update_field(field_id: int, field_data: FieldUpdate, db: Session = Depends(get_db)):
    """Update a field"""
    service = SensorService(db)
    field = service.update_field(field_id, field_data.model_dump(exclude_unset=True))
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")
    return field


@router.delete("/{field_id}", status_code=204)
def delete_field(field_id: int, db: Session = Depends(get_db)):
    """Delete a field"""
    service = SensorService(db)
    success = service.delete_field(field_id)
    if not success:
        raise HTTPException(status_code=404, detail="Field not found")


@router.post("/{field_id}/simulate-readings")
def simulate_field_readings(field_id: int, db: Session = Depends(get_db)):
    """Simulate sensor readings for all sensors in a field (for testing)"""
    service = SensorService(db)
    field = service.get_field(field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")
    readings = service.simulate_all_readings(field_id)
    return {"message": f"Simulated {len(readings)} readings", "readings": readings}