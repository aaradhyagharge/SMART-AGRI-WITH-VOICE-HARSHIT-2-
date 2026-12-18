"""Sensor data management service"""
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import random

from app.models import Field, Sensor, SensorReading
from app.schemas import SensorReadingCreate, SensorCreate, SensorUpdate, SensorReadingBulkCreate, SensorType
from app.config import settings


class SensorService:
    """Service for managing sensors and sensor readings"""

    def __init__(self, db: Session):
        self.db = db

    # Field operations
    def create_field(self, field_data: dict) -> Field:
        field = Field(**field_data)
        self.db.add(field)
        self.db.commit()
        self.db.refresh(field)
        return field

    def get_field(self, field_id: int) -> Optional[Field]:
        return self.db.query(Field).filter(Field.id == field_id).first()

    def get_fields(self, skip: int = 0, limit: int = 100, active_only: bool = True) -> List[Field]:
        query = self.db.query(Field)
        if active_only:
            query = query.filter(Field.is_active == True)
        return query.offset(skip).limit(limit).all()

    def update_field(self, field_id: int, field_data: dict) -> Optional[Field]:
        field = self.get_field(field_id)
        if not field:
            return None
        for key, value in field_data.items():
            if value is not None:
                setattr(field, key, value)
        field.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(field)
        return field

    def delete_field(self, field_id: int) -> bool:
        field = self.get_field(field_id)
        if not field:
            return False
        self.db.delete(field)
        self.db.commit()
        return True

    # Sensor operations
    def create_sensor(self, sensor_data: SensorCreate) -> Sensor:
        sensor = Sensor(**sensor_data.model_dump())
        self.db.add(sensor)
        self.db.commit()
        self.db.refresh(sensor)
        return sensor

    def get_sensor(self, sensor_id: int) -> Optional[Sensor]:
        return self.db.query(Sensor).filter(Sensor.id == sensor_id).first()

    def get_sensors_by_field(self, field_id: int, active_only: bool = True) -> List[Sensor]:
        query = self.db.query(Sensor).filter(Sensor.field_id == field_id)
        if active_only:
            query = query.filter(Sensor.is_active == True)
        return query.all()

    def get_sensors_by_type(self, field_id: int, sensor_type: str, active_only: bool = True) -> List[Sensor]:
        query = self.db.query(Sensor).filter(
            Sensor.field_id == field_id,
            Sensor.sensor_type == sensor_type
        )
        if active_only:
            query = query.filter(Sensor.is_active == True)
        return query.all()

    def update_sensor(self, sensor_id: int, sensor_data: SensorUpdate) -> Optional[Sensor]:
        sensor = self.get_sensor(sensor_id)
        if not sensor:
            return None
        for key, value in sensor_data.model_dump(exclude_unset=True).items():
            if value is not None:
                setattr(sensor, key, value)
        sensor.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(sensor)
        return sensor

    def delete_sensor(self, sensor_id: int) -> bool:
        sensor = self.get_sensor(sensor_id)
        if not sensor:
            return False
        self.db.delete(sensor)
        self.db.commit()
        return True

    # Sensor Reading operations
    def create_reading(self, reading_data: SensorReadingCreate) -> SensorReading:
        reading = SensorReading(**reading_data.model_dump())
        self.db.add(reading)

        # Update sensor's last reading time
        sensor = self.get_sensor(reading_data.sensor_id)
        if sensor:
            sensor.last_reading_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(reading)
        return reading

    def create_bulk_readings(self, bulk_data: SensorReadingBulkCreate) -> List[SensorReading]:
        readings = []
        sensor_updates = {}

        for reading_data in bulk_data.readings:
            reading = SensorReading(**reading_data.model_dump())
            readings.append(reading)

            # Track latest reading time per sensor
            sensor_id = reading_data.sensor_id
            if sensor_id not in sensor_updates or reading.timestamp > sensor_updates[sensor_id]:
                sensor_updates[sensor_id] = reading.timestamp

        self.db.add_all(readings)

        # Update sensor last reading times
        for sensor_id, last_time in sensor_updates.items():
            sensor = self.get_sensor(sensor_id)
            if sensor:
                sensor.last_reading_at = last_time

        self.db.commit()
        for reading in readings:
            self.db.refresh(reading)
        return readings

    def get_latest_reading(self, field_id: int, sensor_type: str) -> Optional[SensorReading]:
        return self.db.query(SensorReading).filter(
            SensorReading.field_id == field_id,
            SensorReading.sensor_type == sensor_type
        ).order_by(desc(SensorReading.timestamp)).first()

    def get_latest_readings_by_field(self, field_id: int) -> Dict[str, Optional[SensorReading]]:
        """Get latest reading for each sensor type in a field"""
        sensor_types = [st.value for st in SensorType]
        result = {}
        for stype in sensor_types:
            reading = self.get_latest_reading(field_id, stype)
            result[stype] = reading
        return result

    def get_readings(
        self,
        field_id: int,
        sensor_type: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 1000
    ) -> List[SensorReading]:
        query = self.db.query(SensorReading).filter(SensorReading.field_id == field_id)

        if sensor_type:
            query = query.filter(SensorReading.sensor_type == sensor_type)
        if start_time:
            query = query.filter(SensorReading.timestamp >= start_time)
        if end_time:
            query = query.filter(SensorReading.timestamp <= end_time)

        return query.order_by(desc(SensorReading.timestamp)).limit(limit).all()

    def get_readings_time_series(
        self,
        field_id: int,
        sensor_type: str,
        hours: int = 24,
        max_points: int = 500
    ) -> Dict[str, List]:
        """Get time series data for charting"""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours)

        readings = self.get_readings(
            field_id=field_id,
            sensor_type=sensor_type,
            start_time=start_time,
            end_time=end_time,
            limit=max_points
        )

        readings.reverse()  # Chronological order

        return {
            "timestamps": [r.timestamp for r in readings],
            "values": [r.value for r in readings],
            "unit": readings[0].unit if readings else ""
        }

    def get_field_summary(self, field_id: int) -> Dict[str, Any]:
        """Get comprehensive field summary with latest readings"""
        field = self.get_field(field_id)
        if not field:
            return {}

        latest_readings = self.get_latest_readings_by_field(field_id)

        # Get sensor status
        sensors = self.get_sensors_by_field(field_id)
        active_sensors = [s for s in sensors if s.is_active]

        return {
            "field_id": field.id,
            "field_name": field.name,
            "crop_type": field.crop_type,
            "location": field.location,
            "area_hectares": field.area_hectares,
            "sensor_count": len(sensors),
            "active_sensors": len(active_sensors),
            "latest_readings": {
                k: (v.value if v else None) for k, v in latest_readings.items()
            },
            "reading_units": {
                k: (v.unit if v else "") for k, v in latest_readings.items()
            },
            "last_reading_times": {
                k: (v.timestamp if v else None) for k, v in latest_readings.items()
            }
        }

    # Simulation for testing
    def simulate_reading(self, field_id: int, sensor_type: str) -> SensorReading:
        """Simulate a sensor reading for testing"""
        sensor = self.db.query(Sensor).filter(
            Sensor.field_id == field_id,
            Sensor.sensor_type == sensor_type,
            Sensor.is_active == True
        ).first()

        if not sensor:
            raise ValueError(f"No active {sensor_type} sensor found for field {field_id}")

        # Generate realistic values based on sensor type
        base_values = {
            "soil_moisture": 45.0,
            "temperature": 25.0,
            "humidity": 65.0,
            "rainfall": 0.0
        }

        variations = {
            "soil_moisture": 15.0,
            "temperature": 8.0,
            "humidity": 20.0,
            "rainfall": 5.0
        }

        units = {
            "soil_moisture": "%",
            "temperature": "°C",
            "humidity": "%",
            "rainfall": "mm"
        }

        base = base_values.get(sensor_type, 0.0)
        variation = variations.get(sensor_type, 5.0)
        value = round(base + random.uniform(-variation, variation), 2)

        # Ensure realistic bounds
        if sensor_type == "soil_moisture":
            value = max(0, min(100, value))
        elif sensor_type == "temperature":
            value = max(-10, min(50, value))
        elif sensor_type == "humidity":
            value = max(0, min(100, value))
        elif sensor_type == "rainfall":
            value = max(0, value)

        reading_data = SensorReadingCreate(
            field_id=field_id,
            sensor_id=sensor.id,
            sensor_type=sensor_type,
            value=value,
            unit=units[sensor_type],
            quality="good"
        )

        return self.create_reading(reading_data)

    def simulate_all_readings(self, field_id: int) -> List[SensorReading]:
        """Simulate readings for all sensor types in a field"""
        readings = []
        for sensor_type in [st.value for st in SensorType]:
            try:
                reading = self.simulate_reading(field_id, sensor_type)
                readings.append(reading)
            except ValueError:
                pass  # No sensor of this type
        return readings