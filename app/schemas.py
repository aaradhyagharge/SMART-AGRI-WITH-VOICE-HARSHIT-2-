"""Pydantic schemas for API validation and serialization"""
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum


# Enums
class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AlertType(str, Enum):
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


class SensorType(str, Enum):
    SOIL_MOISTURE = "soil_moisture"
    TEMPERATURE = "temperature"
    HUMIDITY = "humidity"
    RAINFALL = "rainfall"


class IrrigationEventType(str, Enum):
    SCHEDULED = "scheduled"
    MANUAL = "manual"
    AUTOMATIC = "automatic"
    PREDICTION_BASED = "prediction_based"


class IrrigationStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class GrowthStage(str, Enum):
    SEEDING = "seeding"
    VEGETATIVE = "vegetative"
    FLOWERING = "flowering"
    FRUITING = "fruiting"
    MATURITY = "maturity"


# Field schemas
class FieldBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    location: str = Field(..., min_length=1, max_length=200)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    area_hectares: Optional[float] = Field(None, ge=0)
    soil_type: Optional[str] = None
    crop_type: str = "wheat"
    planting_date: Optional[datetime] = None
    harvest_date: Optional[datetime] = None


class FieldCreate(FieldBase):
    pass


class FieldUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    location: Optional[str] = Field(None, min_length=1, max_length=200)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    area_hectares: Optional[float] = Field(None, ge=0)
    soil_type: Optional[str] = None
    crop_type: Optional[str] = None
    planting_date: Optional[datetime] = None
    harvest_date: Optional[datetime] = None
    is_active: Optional[bool] = None


class FieldResponse(FieldBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Sensor schemas
class SensorBase(BaseModel):
    sensor_type: SensorType
    name: str = Field(..., min_length=1, max_length=100)
    model: Optional[str] = None
    serial_number: Optional[str] = None
    location_description: Optional[str] = None
    depth_cm: Optional[float] = None


class SensorCreate(SensorBase):
    field_id: int


class SensorUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    model: Optional[str] = None
    location_description: Optional[str] = None
    depth_cm: Optional[float] = None
    is_active: Optional[bool] = None
    battery_level: Optional[float] = Field(None, ge=0, le=100)
    firmware_version: Optional[str] = None


class SensorResponse(SensorBase):
    id: int
    field_id: int
    is_active: bool
    last_reading_at: Optional[datetime]
    battery_level: Optional[float]
    firmware_version: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Sensor Reading schemas
class SensorReadingBase(BaseModel):
    sensor_type: SensorType
    value: float
    unit: str
    quality: str = "good"


class SensorReadingCreate(SensorReadingBase):
    field_id: int
    sensor_id: int


class SensorReadingResponse(SensorReadingBase):
    id: int
    field_id: int
    sensor_id: int
    timestamp: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SensorReadingBulkCreate(BaseModel):
    readings: List[SensorReadingCreate]


# Irrigation Event schemas
class IrrigationEventBase(BaseModel):
    event_type: IrrigationEventType
    water_amount_mm: float = Field(..., ge=0)
    duration_minutes: Optional[int] = Field(None, ge=0)
    trigger_reason: Optional[str] = None
    soil_moisture_before: Optional[float] = None
    soil_moisture_after: Optional[float] = None


class IrrigationEventCreate(IrrigationEventBase):
    field_id: int


class IrrigationEventUpdate(BaseModel):
    status: Optional[IrrigationStatus] = None
    water_amount_mm: Optional[float] = Field(None, ge=0)
    duration_minutes: Optional[int] = Field(None, ge=0)
    soil_moisture_after: Optional[float] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class IrrigationEventResponse(IrrigationEventBase):
    id: int
    field_id: int
    status: IrrigationStatus
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Alert schemas
class AlertBase(BaseModel):
    alert_type: AlertType
    severity: AlertSeverity
    title: str
    message: str
    value: Optional[float] = None
    threshold: Optional[float] = None


class AlertCreate(AlertBase):
    field_id: int
    sensor_id: Optional[int] = None


class AlertUpdate(BaseModel):
    is_acknowledged: Optional[bool] = None
    acknowledged_by: Optional[str] = None
    is_resolved: Optional[bool] = None


class AlertResponse(AlertBase):
    id: int
    field_id: int
    sensor_id: Optional[int]
    is_acknowledged: bool
    acknowledged_by: Optional[str]
    acknowledged_at: Optional[datetime]
    is_resolved: bool
    resolved_at: Optional[datetime]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Crop Recommendation schemas
class CropRecommendationBase(BaseModel):
    crop_type: str
    growth_stage: Optional[GrowthStage] = None
    recommended_soil_moisture_min: Optional[float] = None
    recommended_soil_moisture_max: Optional[float] = None
    recommended_temperature_min: Optional[float] = None
    recommended_temperature_max: Optional[float] = None
    recommended_humidity_min: Optional[float] = None
    recommended_humidity_max: Optional[float] = None
    irrigation_frequency_days: Optional[int] = None
    irrigation_amount_mm: Optional[float] = None
    crop_coefficient_kc: Optional[float] = None
    notes: Optional[str] = None
    source: Optional[str] = None
    confidence_score: Optional[float] = Field(None, ge=0, le=1)
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None


class CropRecommendationCreate(CropRecommendationBase):
    field_id: int


class CropRecommendationUpdate(BaseModel):
    crop_type: Optional[str] = None
    growth_stage: Optional[GrowthStage] = None
    recommended_soil_moisture_min: Optional[float] = None
    recommended_soil_moisture_max: Optional[float] = None
    recommended_temperature_min: Optional[float] = None
    recommended_temperature_max: Optional[float] = None
    recommended_humidity_min: Optional[float] = None
    recommended_humidity_max: Optional[float] = None
    irrigation_frequency_days: Optional[int] = None
    irrigation_amount_mm: Optional[float] = None
    crop_coefficient_kc: Optional[float] = None
    notes: Optional[str] = None
    source: Optional[str] = None
    confidence_score: Optional[float] = Field(None, ge=0, le=1)
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None


class CropRecommendationResponse(CropRecommendationBase):
    id: int
    field_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Dashboard and Analytics schemas
class FieldSummary(BaseModel):
    field_id: int
    field_name: str
    crop_type: str
    latest_readings: Dict[str, Optional[float]]
    active_alerts_count: int
    last_irrigation: Optional[datetime]
    soil_moisture_status: str  # optimal, low, high, critical
    temperature_status: str
    humidity_status: str


class DashboardData(BaseModel):
    fields: List[FieldSummary]
    total_fields: int
    active_alerts: int
    last_updated: datetime


class TimeSeriesData(BaseModel):
    field_id: int
    sensor_type: SensorType
    timestamps: List[datetime]
    values: List[float]
    unit: str


class IrrigationPrediction(BaseModel):
    field_id: int
    field_name: str
    crop_type: str
    current_soil_moisture: float
    predicted_soil_moisture: List[float]
    prediction_dates: List[datetime]
    irrigation_required: bool
    recommended_irrigation_mm: float
    recommended_irrigation_date: Optional[datetime]
    confidence: float
    et0: float
    kc: float
    etc: float


class HistoricalAnalysis(BaseModel):
    field_id: int
    field_name: str
    sensor_type: SensorType
    period_start: datetime
    period_end: datetime
    mean: float
    median: float
    std: float
    min: float
    max: float
    trend: str  # increasing, decreasing, stable
    anomalies: List[Dict[str, Any]]


class CropWaterRequirement(BaseModel):
    current_soil_moisture: Optional[float] = None
    field_id: int
    field_name: str
    crop_type: str
    growth_stage: Optional[str]
    kc: float
    et0: float
    etc: float
    effective_rainfall: float
    irrigation_requirement_mm: float
    irrigation_interval_days: int
    recommendation: str