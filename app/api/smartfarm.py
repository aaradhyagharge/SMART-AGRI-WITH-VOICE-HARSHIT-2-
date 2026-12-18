"""SmartFarm voice dashboard API backed by the existing agricultural tables."""
from collections import Counter
from datetime import datetime
from random import uniform, random

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field as Input
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Field, Sensor, SensorReading, Alert, AlertSeverity, AlertType
from services.anomaly import detect_anomalies
from services.irrigation import calculate_irrigation

router = APIRouter(prefix="/api", tags=["SmartFarm"])
ACRE = 0.40468564224
UNITS = {"soil_moisture": "%", "temperature": "°C", "humidity": "%", "rainfall": "mm"}
TRIGGERS = {"Rice": 45, "Tomato": 35, "Sugarcane": 40}


def field_data(db, field):
    values = {}
    for kind in UNITS:
        row = db.query(SensorReading.value).filter_by(field_id=field.id, sensor_type=kind).order_by(
            SensorReading.timestamp.desc(), SensorReading.id.desc()).first()
        if not row:
            return None
        values["moisture" if kind == "soil_moisture" else kind] = row.value
    return dict(id=field.id, name=field.name, crop=(field.crop_type or "wheat").title(),
                area=(field.area_hectares or 0) / ACRE, soil_type=field.soil_type or "Loamy",
                created_at=field.created_at, **values)


def active_fields(db):
    return db.query(Field).filter_by(is_active=True).order_by(Field.id).all()


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    fields, analyses = [], []
    for field in active_fields(db):
        item = field_data(db, field)
        if not item:
            continue
        analysis = detect_anomalies(item)
        analyses.append(analysis)
        item["alerts"] = [a["message"] for a in analysis["alerts"]]
        item["status"] = "Healthy" if analysis["status"] == "Normal" else analysis["status"]
        needed = item["moisture"] < TRIGGERS.get(item["crop"], 30)
        item["irrigation"] = "Required" if needed else "Not Required"
        fields.append(item)
    counts = Counter(a["status"] for a in analyses)
    total = sum(a["total_alerts"] for a in analyses)
    return dict(fields=fields, summary=dict(total_fields=len(fields), alerts=total,
        healthy_fields=counts["Normal"], irrigation_required=sum(f["irrigation"] == "Required" for f in fields)),
        anomalies=dict(fields=analyses, total_fields=len(fields), normal_fields=counts["Normal"],
        warning_fields=counts["Warning"], critical_fields=counts["Critical"], total_alerts=total,
        warning_alerts=sum(a["warning_count"] for a in analyses),
        critical_alerts=sum(a["critical_count"] for a in analyses)))


@router.get("/irrigation/{field_id}")
def irrigation(field_id: int, db: Session = Depends(get_db)):
    field = db.query(Field).filter_by(id=field_id, is_active=True).first()
    item = field_data(db, field) if field else None
    if not item:
        raise HTTPException(404, "Field or readings unavailable")
    return calculate_irrigation(item)


@router.get("/history/{field_id}")
def history(field_id: int, limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)):
    rows = db.query(SensorReading).filter_by(field_id=field_id).order_by(
        SensorReading.timestamp.desc()).limit(limit * len(UNITS)).all()
    samples = {}
    for row in rows:
        sample = samples.setdefault(row.timestamp, dict(timestamp=row.timestamp))
        key = "moisture" if row.sensor_type == "soil_moisture" else row.sensor_type
        sample[key] = row.value
    return [s for s in reversed(list(samples.values())) if len(s) == 5]


def parameter_name(kind):
    return kind.value.rsplit("_", 1)[0].replace("_", " ").title()


@router.get("/alerts/history")
def history_alerts(field_id: str = "all", severity: str = "all", parameter: str = "all",
                   limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)):
    query = db.query(Alert, Field).join(Field, Field.id == Alert.field_id)
    if field_id.isdigit():
        query = query.filter(Field.id == int(field_id))
    if severity != "all":
        query = query.filter(Alert.severity.in_([s for s in AlertSeverity if s.value == severity.lower()]))
    if parameter != "all":
        query = query.filter(Alert.alert_type.in_([t for t in AlertType if parameter_name(t) == parameter]))
    rows = query.order_by(Alert.created_at.desc()).limit(limit).all()
    alerts = [dict(id=a.id, field_id=f.id, field_name=f.name, crop=f.crop_type,
                   timestamp=a.created_at, parameter=parameter_name(a.alert_type), value=a.value,
                   threshold=a.threshold, severity=a.severity.value.title(), message=a.title,
                   recommendation=a.message) for a, f in rows]
    return dict(alerts=alerts, total_alerts=len(alerts),
                critical_alerts=sum(a["severity"] == "Critical" for a in alerts),
                warning_alerts=sum(a["severity"] == "Warning" for a in alerts))


@router.get("/alerts/statistics")
def statistics(db: Session = Depends(get_db)):
    rows = db.query(Field.id, Field.name, Alert.alert_type, Alert.severity, Alert.is_resolved,
                    func.count(Alert.id)).join(Alert, Field.id == Alert.field_id).group_by(
                    Field.id, Field.name, Alert.alert_type, Alert.severity, Alert.is_resolved)
    fields, params, severity = Counter(), Counter(), Counter()
    active = 0
    for fid, name, kind, level, resolved, count in rows:
        fields[fid, name] += count
        params[parameter_name(kind)] += count
        severity[level.value] += count
        if not resolved:
            active += count
    return dict(total_alerts=sum(fields.values()), active_alerts=active,
                critical_alerts=severity["critical"], warning_alerts=severity["warning"],
                field_statistics=[dict(field_id=i, field_name=n, total=c) for (i,n),c in fields.most_common()],
                parameter_statistics=[dict(parameter=p, total=c) for p,c in params.most_common()])


class NewField(BaseModel):
    name: str = Input(min_length=1, max_length=100)
    crop: str = Input(min_length=1, max_length=50)
    area: float = Input(gt=0, allow_inf_nan=False)
    soil_type: str = Input(min_length=1, max_length=50)


def simulate(db, field):
    prev = field_data(db, field) or dict(moisture=45, temperature=25, humidity=65)
    rain = round(uniform(0.5, 5), 1) if random() < 0.08 else 0
    values = dict(soil_moisture=min(95, max(5, prev["moisture"] + uniform(-2.5, 2) + rain / 2)),
                  temperature=min(48, max(15, prev["temperature"] + uniform(-1.5, 1.5))),
                  humidity=min(95, max(15, prev["humidity"] + uniform(-3, 3))), rainfall=rain)
    now = datetime.utcnow()
    sensors = {s.sensor_type:s for s in field.sensors if s.is_active}
    if not UNITS.keys() <= sensors.keys():
        return
    for kind, value in values.items():
        sensor = sensors[kind]
        sensor.last_reading_at = now
        db.add(SensorReading(field_id=field.id, sensor_id=sensor.id, sensor_type=kind,
                             value=round(value, 1), unit=UNITS[kind], timestamp=now))
    db.flush()
    current = detect_anomalies(field_data(db, field))["alerts"]
    existing = db.query(Alert).filter_by(field_id=field.id, is_resolved=False).all()
    for alert in existing:
        if alert.alert_type.value.rsplit("_", 1)[0] in UNITS and alert.sensor_id in {
                s.id for s in sensors.values()} and not any(
                a["message"] == alert.title and a["severity"].lower() == alert.severity.value for a in current):
            alert.is_resolved = True
            alert.resolved_at = now
    for a in current:
        if any(old.title == a["message"] and not old.is_resolved for old in existing):
            continue
        kind = a["parameter"].lower().replace(" ", "_")
        suffix = "high" if a["value"] >= a["threshold"] else "low"
        db.add(Alert(field_id=field.id, sensor_id=sensors[kind].id, alert_type=AlertType(kind+"_"+suffix),
                     severity=AlertSeverity(a["severity"].lower()), title=a["message"],
                     message=a["recommendation"], value=a["value"], threshold=a["threshold"]))


@router.post("/fields")
def create(data: NewField, db: Session = Depends(get_db)):
    field = Field(name=data.name, location="Unknown", crop_type=data.crop.lower(),
                  area_hectares=data.area * ACRE, soil_type=data.soil_type)
    field.sensors = [Sensor(name=kind, sensor_type=kind) for kind in UNITS]
    db.add(field)
    db.flush()
    simulate(db, field)
    db.commit()
    return {"id": field.id}


@router.post("/simulate")
def refresh(db: Session = Depends(get_db)):
    for field in active_fields(db):
        simulate(db, field)
    db.commit()
    return {"success": True}
