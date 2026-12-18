"""Database models for Smart Agriculture System"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Enum, Boolean, Text, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum
from datetime import datetime
from typing import Optional


class AlertSeverity(str, enum.Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AlertType(str, enum.Enum):
    SOIL_MOISTURE_LOW = "soil_moisture_low"
    SOIL_MOISTURE_HIGH = "soil_moisture_high"
    TEMPERATURE_LOW = "temperature_low"
    TEMPERATURE_HIGH = "temperature_high"
    HUMIDITY_LOW = "humidity_low"
    HUMIDITY_HIGH = "humidity_high"
    RAINFALL_HIGH = "rainfall_high"
    IRRIGATION_REQUIRED = "irrigation_required"
    IRRIGATION_COMPLETED = "irrigation_completed"
    SENSOR_OFFLINE = "sensor_offline"
    PREDICTION_WARNING = "prediction_warning"


class Field(Base):
    """Agricultural field model"""
    __tablename__ = "fields"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    location = Column(String(200), nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    area_hectares = Column(Float, nullable=True)
    soil_type = Column(String(50), nullable=True)
    crop_type = Column(String(50), nullable=True, default="wheat")
    planting_date = Column(DateTime, nullable=True)
    harvest_date = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    sensors = relationship("Sensor", back_populates="field", cascade="all, delete-orphan")
    readings = relationship("SensorReading", back_populates="field", cascade="all, delete-orphan")
    irrigation_events = relationship("IrrigationEvent", back_populates="field", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="field", cascade="all, delete-orphan")
    crop_recommendations = relationship("CropRecommendation", back_populates="field", cascade="all, delete-orphan")


class Sensor(Base):
    """Sensor model for monitoring equipment"""
    __tablename__ = "sensors"

    id = Column(Integer, primary_key=True, index=True)
    field_id = Column(Integer, ForeignKey("fields.id"), nullable=False, index=True)
    sensor_type = Column(String(50), nullable=False, index=True)  # soil_moisture, temperature, humidity, rainfall
    name = Column(String(100), nullable=False)
    model = Column(String(100), nullable=True)
    serial_number = Column(String(100), nullable=True, unique=True, index=True)
    location_description = Column(String(200), nullable=True)
    depth_cm = Column(Float, nullable=True)  # For soil sensors
    is_active = Column(Boolean, default=True)
    last_reading_at = Column(DateTime, nullable=True)
    battery_level = Column(Float, nullable=True)
    firmware_version = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    field = relationship("Field", back_populates="sensors")
    readings = relationship("SensorReading", back_populates="sensor", cascade="all, delete-orphan")

    # Composite index for common queries
    __table_args__ = (
        Index("ix_sensor_field_type", "field_id", "sensor_type"),
    )


class SensorReading(Base):
    """Sensor reading data model"""
    __tablename__ = "sensor_readings"

    id = Column(Integer, primary_key=True, index=True)
    field_id = Column(Integer, ForeignKey("fields.id"), nullable=False, index=True)
    sensor_id = Column(Integer, ForeignKey("sensors.id"), nullable=False, index=True)
    sensor_type = Column(String(50), nullable=False, index=True)
    value = Column(Float, nullable=False)
    unit = Column(String(20), nullable=False)
    quality = Column(String(20), default="good")  # good, questionable, bad
    timestamp = Column(DateTime, default=func.now(), index=True)
    created_at = Column(DateTime, default=func.now())

    # Relationships
    field = relationship("Field", back_populates="readings")
    sensor = relationship("Sensor", back_populates="readings")

    # Composite indexes for common queries
    __table_args__ = (
        Index("ix_reading_field_type_time", "field_id", "sensor_type", "timestamp"),
        Index("ix_reading_sensor_time", "sensor_id", "timestamp"),
    )


class IrrigationEvent(Base):
    """Irrigation event tracking"""
    __tablename__ = "irrigation_events"

    id = Column(Integer, primary_key=True, index=True)
    field_id = Column(Integer, ForeignKey("fields.id"), nullable=False, index=True)
    event_type = Column(String(50), nullable=False)  # scheduled, manual, automatic, prediction_based
    water_amount_mm = Column(Float, nullable=False)
    duration_minutes = Column(Integer, nullable=True)
    trigger_reason = Column(String(200), nullable=True)
    soil_moisture_before = Column(Float, nullable=True)
    soil_moisture_after = Column(Float, nullable=True)
    status = Column(String(20), default="pending")  # pending, in_progress, completed, failed, cancelled
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    field = relationship("Field", back_populates="irrigation_events")

    __table_args__ = (
        Index("ix_irrigation_field_time", "field_id", "created_at"),
    )


class Alert(Base):
    """System alerts and notifications"""
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    field_id = Column(Integer, ForeignKey("fields.id"), nullable=False, index=True)
    sensor_id = Column(Integer, ForeignKey("sensors.id"), nullable=True, index=True)
    alert_type = Column(Enum(AlertType, inherit_schema=True), nullable=False, index=True)
    severity = Column(Enum(AlertSeverity, inherit_schema=True), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    value = Column(Float, nullable=True)  # The value that triggered the alert
    threshold = Column(Float, nullable=True)  # The threshold that was crossed
    is_acknowledged = Column(Boolean, default=False)
    acknowledged_by = Column(String(100), nullable=True)
    acknowledged_at = Column(DateTime, nullable=True)
    is_resolved = Column(Boolean, default=False)
    resolved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now(), index=True)

    # Relationships
    field = relationship("Field", back_populates="alerts")
    sensor = relationship("Sensor")

    __table_args__ = (
        Index("ix_alert_field_severity_time", "field_id", "severity", "created_at"),
        Index("ix_alert_unresolved", "is_resolved", "created_at"),
    )


class CropRecommendation(Base):
    """Crop-specific recommendations for water management"""
    __tablename__ = "crop_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    field_id = Column(Integer, ForeignKey("fields.id"), nullable=False, index=True)
    crop_type = Column(String(50), nullable=False, index=True)
    growth_stage = Column(String(50), nullable=True)  # seeding, vegetative, flowering, fruiting, maturity
    recommended_soil_moisture_min = Column(Float, nullable=True)
    recommended_soil_moisture_max = Column(Float, nullable=True)
    recommended_temperature_min = Column(Float, nullable=True)
    recommended_temperature_max = Column(Float, nullable=True)
    recommended_humidity_min = Column(Float, nullable=True)
    recommended_humidity_max = Column(Float, nullable=True)
    irrigation_frequency_days = Column(Integer, nullable=True)
    irrigation_amount_mm = Column(Float, nullable=True)
    crop_coefficient_kc = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)
    source = Column(String(100), nullable=True)  # manual, ml_model, expert_system
    confidence_score = Column(Float, nullable=True)
    valid_from = Column(DateTime, nullable=True)
    valid_until = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    field = relationship("Field", back_populates="crop_recommendations")

    __table_args__ = (
        Index("ix_crop_rec_field_crop", "field_id", "crop_type"),
    )
