"""Alert management API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from app.database import get_db
from app.schemas import AlertCreate, AlertUpdate, AlertResponse
from app.models import AlertSeverity
from app.services.alert_service import AlertService

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.post("/", response_model=AlertResponse, status_code=201)
def create_alert(alert_data: AlertCreate, db: Session = Depends(get_db)):
    """Create a manual alert"""
    service = AlertService(db)
    return service.create_manual_alert(alert_data)


@router.get("/", response_model=List[AlertResponse])
def get_alerts(
    field_id: Optional[int] = Query(None),
    severity: Optional[AlertSeverity] = Query(None),
    is_resolved: Optional[bool] = Query(None),
    days: int = Query(30, ge=1, le=365),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """Get alerts with filters"""
    service = AlertService(db)
    start_time = datetime.utcnow() - timedelta(days=days)
    return service.get_alerts(
        field_id=field_id,
        severity=severity,
        is_resolved=is_resolved,
        start_time=start_time,
        skip=skip,
        limit=limit
    )


@router.get("/active", response_model=List[AlertResponse])
def get_active_alerts(
    field_id: Optional[int] = Query(None),
    db: Session = Depends(get_db)
):
    """Get all active (unresolved) alerts"""
    service = AlertService(db)
    return service.get_active_alerts(field_id)


@router.get("/counts")
def get_alert_counts(db: Session = Depends(get_db)):
    """Get alert counts by field and severity"""
    service = AlertService(db)
    return service.get_alert_counts_by_field()


@router.get("/{alert_id}", response_model=AlertResponse)
def get_alert(alert_id: int, db: Session = Depends(get_db)):
    """Get a specific alert"""
    service = AlertService(db)
    alert = service.get_alert(alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.put("/{alert_id}", response_model=AlertResponse)
def update_alert(alert_id: int, alert_data: AlertUpdate, db: Session = Depends(get_db)):
    """Update an alert (acknowledge/resolve)"""
    service = AlertService(db)
    alert = service.get_alert(alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    if alert_data.is_acknowledged is not None and alert_data.is_acknowledged and not alert.is_acknowledged:
        alert = service.acknowledge_alert(alert_id, alert_data.acknowledged_by or "system")
    elif alert_data.is_resolved is not None and alert_data.is_resolved and not alert.is_resolved:
        alert = service.resolve_alert(alert_id)
    else:
        # Generic update
        for key, value in alert_data.model_dump(exclude_unset=True).items():
            if value is not None and key not in ["is_acknowledged", "is_resolved", "acknowledged_by"]:
                setattr(alert, key, value)
        db.commit()
        db.refresh(alert)

    return alert


@router.post("/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: int, acknowledged_by: str = Query("system"), db: Session = Depends(get_db)):
    """Acknowledge an alert"""
    service = AlertService(db)
    alert = service.acknowledge_alert(alert_id, acknowledged_by)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return {"message": "Alert acknowledged", "alert": alert}


@router.post("/{alert_id}/resolve")
def resolve_alert(alert_id: int, db: Session = Depends(get_db)):
    """Resolve an alert"""
    service = AlertService(db)
    alert = service.resolve_alert(alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return {"message": "Alert resolved", "alert": alert}


@router.post("/bulk-resolve")
def bulk_resolve_alerts(alert_ids: List[int], db: Session = Depends(get_db)):
    """Resolve multiple alerts at once"""
    service = AlertService(db)
    count = service.bulk_resolve_alerts(alert_ids)
    return {"message": f"Resolved {count} alerts", "count": count}


@router.post("/check-sensors-offline")
def check_offline_sensors(max_minutes: int = Query(30, ge=5, le=1440), db: Session = Depends(get_db)):
    """Check for sensors that haven't reported recently"""
    service = AlertService(db)
    alerts = service.check_sensor_offline(max_minutes)
    return {"message": f"Created {len(alerts)} offline sensor alerts", "alerts": alerts}