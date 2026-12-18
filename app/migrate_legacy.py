"""Merge the two legacy Flask snapshots into an empty FastAPI PostgreSQL schema."""
import argparse
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import func, select, text

from app.database import Base, SessionLocal, init_db, postgres
from app.models import Alert, AlertSeverity, AlertType, Field, Sensor, SensorReading

ROOT = Path(__file__).resolve().parents[1]
UNITS = {"soil_moisture": "%", "temperature": "°C", "humidity": "%", "rainfall": "mm"}


def read_snapshot(path):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        fields = db.execute("SELECT id,name,crop,area,soil_type,created_at FROM fields ORDER BY id").fetchall()
        readings = db.execute("SELECT field_id,timestamp,moisture,temperature,humidity,rainfall FROM sensor_history").fetchall()
        alerts = db.execute("""SELECT field_id,timestamp,parameter,message,severity,value,
                               threshold,recommendation FROM alert_history""").fetchall()
        active = set(db.execute("SELECT field_id,parameter,message,severity FROM active_anomalies"))
        return fields, readings, alerts, active


def merge():
    a = read_snapshot(ROOT / "database/farm.db")
    b = read_snapshot(ROOT / "Smart_Agriculture/database/farm.db")
    if a[0] != b[0]:
        raise ValueError("Field metadata differs. Reconcile the sources before importing.")
    readings = sorted(set(a[1] + b[1]))
    if len({r[:2] for r in readings}) != len(readings):
        raise ValueError("Conflicting readings for the same field and timestamp")
    alerts = sorted(set(a[2] + b[2]))
    newest = max((a, b), key=lambda s: max(row[1] for row in s[1]))
    active = {}
    for row in alerts:
        key = (row[0], *row[2:5])
        if key in newest[3]:
            active[key] = row
    if active.keys() != newest[3]:
        raise ValueError("Missing history for an active anomaly")
    return a[0], readings, alerts, set(active.values())


def utc(value):
    # The Flask snapshots used local datetime.now() in India.
    return datetime.fromisoformat(value) - timedelta(hours=5, minutes=30)


def migrate(apply=False):
    fields, readings, alerts, active = merge()
    expected = {Field: len(fields), Sensor: len(fields)*4,
                SensorReading: len(readings)*4, Alert: len(alerts)}
    print({model.__tablename__: n for model, n in expected.items()}, "active:", len(active))
    if not apply:
        return
    if not postgres:
        raise ValueError("Set DATABASE_URL to the target PostgreSQL database first")
    init_db()
    with SessionLocal.begin() as db:
        for table in Base.metadata.sorted_tables:
            db.execute(text(f"LOCK TABLE agri.{table.name} IN EXCLUSIVE MODE NOWAIT"))
            if db.scalar(select(func.count()).select_from(table)):
                raise ValueError(f"Import requires empty tables. Found data in {table.name}")
        sensors = {}
        for fid, name, crop, acres, soil, created in fields:
            field = Field(name=name, crop_type=crop.lower(), location="Unknown",
                          area_hectares=acres*0.40468564224, soil_type=soil, created_at=utc(created))
            db.add(field)
            latest = max(utc(t) for f, t, *_ in readings if f == fid)
            for kind in UNITS:
                sensor = Sensor(field=field, name=kind, sensor_type=kind,
                                created_at=utc(created), last_reading_at=latest)
                db.add(sensor)
                sensors[fid, kind] = sensor
        db.flush()
        batch = []
        for fid, stamp, *values in readings:
            for kind, value in zip(UNITS, values, strict=True):
                sensor = sensors[fid, kind]
                batch.append(dict(field_id=sensor.field_id, sensor_id=sensor.id, sensor_type=kind,
                                  value=value, unit=UNITS[kind], timestamp=utc(stamp), created_at=utc(stamp)))
        db.execute(SensorReading.__table__.insert(), batch)
        for row in alerts:
            fid, stamp, parameter, message, severity, value, threshold, advice = row
            kind = parameter.lower().replace(" ", "_")
            sensor = sensors[fid, kind]
            direction = message.split()[0].lower()
            db.add(Alert(field_id=sensor.field_id, sensor_id=sensor.id,
                         alert_type=AlertType(f"{kind}_{direction}"), severity=AlertSeverity(severity.lower()),
                         title=message, message=advice or message, value=value, threshold=threshold,
                         created_at=utc(stamp), is_resolved=row not in active))
        db.flush()
        for model, count in expected.items():
            if db.scalar(select(func.count()).select_from(model)) != count:
                raise RuntimeError(f"Unexpected count in {model.__tablename__}")
    print("Import committed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Write to PostgreSQL after preview")
    migrate(parser.parse_args().apply)
