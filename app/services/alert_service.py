"""Alert management service"""
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_, or_
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from app.models import Alert, AlertType, AlertSeverity, Field, Sensor, SensorReading
from app.schemas import AlertCreate, AlertUpdate
from app.config import settings


class AlertService:
    """Service for managing alerts and notifications"""

    def __init__(self, db: Session):
        self.db = db
        self.thresholds = {
            "soil_moisture": {
                "min": settings.sensor_thresholds_soil_moisture_min,
                "max": settings.sensor_thresholds_soil_moisture_max,
                "critical_min": settings.sensor_thresholds_soil_moisture_critical_min,
                "critical_max": settings.sensor_thresholds_soil_moisture_critical_max
            },
            "temperature": {
                "min": settings.sensor_thresholds_temperature_min,
                "max": settings.sensor_thresholds_temperature_max,
                "critical_min": settings.sensor_thresholds_temperature_critical_min,
                "critical_max": settings.sensor_thresholds_temperature_critical_max
            },
            "humidity": {
                "min": settings.sensor_thresholds_humidity_min,
                "max": settings.sensor_thresholds_humidity_max,
                "critical_min": settings.sensor_thresholds_humidity_critical_min,
                "critical_max": settings.sensor_thresholds_humidity_critical_max
            },
            "rainfall": {
                "min": settings.sensor_thresholds_rainfall_min,
                "max": settings.sensor_thresholds_rainfall_max,
                "critical_min": settings.sensor_thresholds_rainfall_critical_min,
                "critical_max": settings.sensor_thresholds_rainfall_critical_max
            }
        }

    def check_and_create_alerts(self, field_id: int, readings: Dict[str, SensorReading]) -> List[Alert]:
        """Check sensor readings against thresholds and create alerts if needed"""
        alerts_created = []

        for sensor_type, reading in readings.items():
            if not reading:
                continue

            threshold = self.thresholds.get(sensor_type)
            if not threshold:
                continue

            value = reading.value
            sensor_id = reading.sensor_id

            # Check critical thresholds first
            if value <= threshold["critical_min"]:
                alert = self._create_alert(
                    field_id=field_id,
                    sensor_id=sensor_id,
                    alert_type=self._get_alert_type(sensor_type, "low", True),
                    severity=AlertSeverity.CRITICAL,
                    title=f"Critical {sensor_type.replace('_', ' ').title()} Low",
                    message=f"{sensor_type.replace('_', ' ').title()} has dropped to critically low level: {value} {reading.unit}",
                    value=value,
                    threshold=threshold["critical_min"]
                )
                alerts_created.append(alert)

            elif value >= threshold["critical_max"]:
                alert = self._create_alert(
                    field_id=field_id,
                    sensor_id=sensor_id,
                    alert_type=self._get_alert_type(sensor_type, "high", True),
                    severity=AlertSeverity.CRITICAL,
                    title=f"Critical {sensor_type.replace('_', ' ').title()} High",
                    message=f"{sensor_type.replace('_', ' ').title()} has risen to critically high level: {value} {reading.unit}",
                    value=value,
                    threshold=threshold["critical_max"]
                )
                alerts_created.append(alert)

            # Check warning thresholds
            elif value <= threshold["min"]:
                alert = self._create_alert(
                    field_id=field_id,
                    sensor_id=sensor_id,
                    alert_type=self._get_alert_type(sensor_type, "low", False),
                    severity=AlertSeverity.WARNING,
                    title=f"Low {sensor_type.replace('_', ' ').title()}",
                    message=f"{sensor_type.replace('_', ' ').title()} is below optimal range: {value} {reading.unit}",
                    value=value,
                    threshold=threshold["min"]
                )
                alerts_created.append(alert)

            elif value >= threshold["max"]:
                alert = self._create_alert(
                    field_id=field_id,
                    sensor_id=sensor_id,
                    alert_type=self._get_alert_type(sensor_type, "high", False),
                    severity=AlertSeverity.WARNING,
                    title=f"High {sensor_type.replace('_', ' ').title()}",
                    message=f"{sensor_type.replace('_', ' ').title()} is above optimal range: {value} {reading.unit}",
                    value=value,
                    threshold=threshold["max"]
                )
                alerts_created.append(alert)

        return alerts_created

    def _get_alert_type(self, sensor_type: str, direction: str, critical: bool) -> AlertType:
        """Map sensor type and direction to alert type"""
        prefix = "CRITICAL_" if critical else ""
        mapping = {
            "soil_moisture": {
                "low": AlertType.SOIL_MOISTURE_LOW,
                "high": AlertType.SOIL_MOISTURE_HIGH
            },
            "temperature": {
                "low": AlertType.TEMPERATURE_LOW,
                "high": AlertType.TEMPERATURE_HIGH
            },
            "humidity": {
                "low": AlertType.HUMIDITY_LOW,
                "high": AlertType.HUMIDITY_HIGH
            },
            "rainfall": {
                "low": AlertType.SOIL_MOISTURE_LOW,  # Not typically used
                "high": AlertType.RAINFALL_HIGH
            }
        }
        return mapping.get(sensor_type, {}).get(direction, AlertType.SOIL_MOISTURE_LOW)

    def _create_alert(
        self,
        field_id: int,
        sensor_id: int,
        alert_type: AlertType,
        severity: AlertSeverity,
        title: str,
        message: str,
        value: float,
        threshold: float
    ) -> Alert:
        """Create a new alert, checking for cooldown"""
        # Check cooldown - don't create duplicate alerts within cooldown period
        cooldown_time = datetime.utcnow() - timedelta(minutes=settings.alert_cooldown_minutes)

        existing = self.db.query(Alert).filter(
            Alert.field_id == field_id,
            Alert.sensor_id == sensor_id,
            Alert.alert_type == alert_type,
            Alert.severity == severity,
            Alert.created_at > cooldown_time,
            Alert.is_resolved == False
        ).first()

        if existing:
            return existing

        alert = Alert(
            field_id=field_id,
            sensor_id=sensor_id,
            alert_type=alert_type,
            severity=severity,
            title=title,
            message=message,
            value=value,
            threshold=threshold
        )

        self.db.add(alert)
        self.db.commit()
        self.db.refresh(alert)
        return alert

    def create_manual_alert(self, alert_data: AlertCreate) -> Alert:
        """Create a manual alert"""
        alert = Alert(**alert_data.model_dump())
        self.db.add(alert)
        self.db.commit()
        self.db.refresh(alert)
        return alert

    def get_alert(self, alert_id: int) -> Optional[Alert]:
        return self.db.query(Alert).filter(Alert.id == alert_id).first()

    def get_alerts(
        self,
        field_id: Optional[int] = None,
        severity: Optional[AlertSeverity] = None,
        is_resolved: Optional[bool] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Alert]:
        query = self.db.query(Alert)

        if field_id:
            query = query.filter(Alert.field_id == field_id)
        if severity:
            query = query.filter(Alert.severity == severity)
        if is_resolved is not None:
            query = query.filter(Alert.is_resolved == is_resolved)
        if start_time:
            query = query.filter(Alert.created_at >= start_time)
        if end_time:
            query = query.filter(Alert.created_at <= end_time)

        return query.order_by(desc(Alert.created_at)).offset(skip).limit(limit).all()

    def get_active_alerts(self, field_id: Optional[int] = None) -> List[Alert]:
        """Get all unresolved alerts"""
        query = self.db.query(Alert).filter(Alert.is_resolved == False)
        if field_id:
            query = query.filter(Alert.field_id == field_id)
        return query.order_by(desc(Alert.created_at)).all()

    def get_alert_counts_by_field(self) -> Dict[int, Dict[str, int]]:
        """Get alert counts grouped by field and severity"""
        results = self.db.query(
            Alert.field_id,
            Alert.severity,
            func.count(Alert.id).label("count")
        ).filter(Alert.is_resolved == False).group_by(
            Alert.field_id, Alert.severity
        ).all()

        counts = {}
        for field_id, severity, count in results:
            if field_id not in counts:
                counts[field_id] = {"info": 0, "warning": 0, "critical": 0, "total": 0}
            counts[field_id][severity.value] = count
            counts[field_id]["total"] += count

        return counts

    def acknowledge_alert(self, alert_id: int, acknowledged_by: str) -> Optional[Alert]:
        alert = self.get_alert(alert_id)
        if not alert:
            return None

        alert.is_acknowledged = True
        alert.acknowledged_by = acknowledged_by
        alert.acknowledged_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(alert)
        return alert

    def resolve_alert(self, alert_id: int) -> Optional[Alert]:
        alert = self.get_alert(alert_id)
        if not alert:
            return None

        alert.is_resolved = True
        alert.resolved_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(alert)
        return alert

    def bulk_resolve_alerts(self, alert_ids: List[int]) -> int:
        count = self.db.query(Alert).filter(
            Alert.id.in_(alert_ids),
            Alert.is_resolved == False
        ).update({
            "is_resolved": True,
            "resolved_at": datetime.utcnow()
        }, synchronize_session=False)
        self.db.commit()
        return count

    def check_sensor_offline(self, max_minutes: int = 30) -> List[Alert]:
        """Check for sensors that haven't reported recently"""
        cutoff = datetime.utcnow() - timedelta(minutes=max_minutes)
        alerts = []

        sensors = self.db.query(Sensor).filter(
            Sensor.is_active == True,
            Sensor.last_reading_at < cutoff
        ).all()

        for sensor in sensors:
            # Check if alert already exists
            existing = self.db.query(Alert).filter(
                Alert.field_id == sensor.field_id,
                Alert.sensor_id == sensor.id,
                Alert.alert_type == AlertType.SENSOR_OFFLINE,
                Alert.is_resolved == False
            ).first()

            if not existing:
                alert = Alert(
                    field_id=sensor.field_id,
                    sensor_id=sensor.id,
                    alert_type=AlertType.SENSOR_OFFLINE,
                    severity=AlertSeverity.WARNING,
                    title=f"Sensor Offline: {sensor.name}",
                    message=f"Sensor {sensor.name} ({sensor.sensor_type}) has not reported in over {max_minutes} minutes",
                    value=None,
                    threshold=None
                )
                self.db.add(alert)
                alerts.append(alert)

        self.db.commit()
        for alert in alerts:
            self.db.refresh(alert)
        return alerts