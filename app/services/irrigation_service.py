"""Irrigation management and prediction service"""
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import math
import numpy as np
from app.models import Field, SensorReading, IrrigationEvent, CropRecommendation, Sensor
from app.schemas import IrrigationStatus
from app.schemas import IrrigationEventCreate, IrrigationEventUpdate, IrrigationPrediction, CropWaterRequirement
from app.config import settings


class IrrigationService:
    """Service for irrigation management and water requirement predictions"""

    def __init__(self, db: Session):
        self.db = db
        self.crop_coefficients = {
            "wheat": getattr(settings, 'irrigation_crop_coefficients_wheat', 1.15),
            "rice": getattr(settings, 'irrigation_crop_coefficients_rice', 1.20),
            "maize": getattr(settings, 'irrigation_crop_coefficients_maize', 1.20),
            "soybean": getattr(settings, 'irrigation_crop_coefficients_soybean', 1.15),
            "cotton": getattr(settings, 'irrigation_crop_coefficients_cotton', 0.95),
            "tomato": getattr(settings, 'irrigation_crop_coefficients_tomato', 1.15),
            "potato": getattr(settings, 'irrigation_crop_coefficients_potato', 1.15),
            "onion": getattr(settings, 'irrigation_crop_coefficients_onion', 1.05),
            "carrot": getattr(settings, 'irrigation_crop_coefficients_carrot', 1.05),
            "lettuce": getattr(settings, 'irrigation_crop_coefficients_lettuce', 1.00),
        }
        self.efficiency_factor = getattr(settings, 'irrigation_efficiency_factor', 0.85)
        self.et0_default = getattr(settings, 'irrigation_et0_default', 5.0)

    def calculate_etc(self, crop_type: str, et0: Optional[float] = None) -> float:
        """Calculate crop evapotranspiration (ETc) = Kc * ET0"""
        kc = self.crop_coefficients.get(crop_type.lower(), 1.0)
        et0 = et0 or self.et0_default
        return kc * et0

    def calculate_irrigation_requirement(
        self,
        field_id: int,
        current_soil_moisture: float,
        crop_type: str,
        et0: Optional[float] = None,
        effective_rainfall: float = 0.0,
        root_zone_depth_mm: float = 1000.0,  # mm
        available_water_capacity: float = 0.15  # m3/m3 (15%)
    ) -> Dict[str, Any]:
        """Calculate irrigation water requirement"""
        etc = self.calculate_etc(crop_type, et0)
        field = self.db.query(Field).filter(Field.id == field_id).first()

        # Get crop recommendation if exists
        crop_rec = self.db.query(CropRecommendation).filter(
            CropRecommendation.field_id == field_id,
            CropRecommendation.crop_type == crop_type
        ).first()

        # Target soil moisture range
        target_min = crop_rec.recommended_soil_moisture_min if crop_rec and crop_rec.recommended_soil_moisture_min else 40.0
        target_max = crop_rec.recommended_soil_moisture_max if crop_rec and crop_rec.recommended_soil_moisture_max else 70.0
        target_optimal = (target_min + target_max) / 2

        # Calculate water needed to reach target
        # Soil moisture deficit in mm
        deficit = (target_optimal - current_soil_moisture) / 100.0 * root_zone_depth_mm * available_water_capacity
        deficit = max(0, deficit)

        # Account for effective rainfall
        net_requirement = max(0, deficit - effective_rainfall)

        # Account for irrigation efficiency
        gross_requirement = net_requirement / self.efficiency_factor

        # Daily ETc
        daily_etc = etc

        # Days until irrigation needed (if no rain)
        days_until_irrigation = deficit / daily_etc if daily_etc > 0 else 999

        return {
            "crop_type": crop_type,
            "kc": self.crop_coefficients.get(crop_type.lower(), 1.0),
            "et0": et0 or self.et0_default,
            "etc": etc,
            "current_soil_moisture": current_soil_moisture,
            "target_soil_moisture": target_optimal,
            "target_min": target_min,
            "target_max": target_max,
            "deficit_mm": round(deficit, 2),
            "effective_rainfall": effective_rainfall,
            "net_requirement_mm": round(net_requirement, 2),
            "gross_requirement_mm": round(gross_requirement, 2),
            "daily_etc_mm": round(daily_etc, 2),
            "days_until_irrigation": round(days_until_irrigation, 1),
            "irrigation_required": current_soil_moisture < target_min,
            "efficiency_factor": self.efficiency_factor
        }

    def predict_irrigation_schedule(
        self,
        field_id: int,
        days_ahead: int = 7
    ) -> IrrigationPrediction:
        """Predict irrigation needs for the next N days"""
        field = self.db.query(Field).filter(Field.id == field_id).first()
        if not field:
            raise ValueError("Field not found")

        crop_type = field.crop_type or "wheat"

        # Get latest soil moisture reading
        latest_moisture = self.db.query(SensorReading).filter(
            SensorReading.field_id == field_id,
            SensorReading.sensor_type == "soil_moisture"
        ).order_by(desc(SensorReading.timestamp)).first()

        current_moisture = latest_moisture.value if latest_moisture else 50.0

        # Get recent rainfall
        recent_rainfall = self.db.query(func.sum(SensorReading.value)).filter(
            SensorReading.field_id == field_id,
            SensorReading.sensor_type == "rainfall",
            SensorReading.timestamp >= datetime.utcnow() - timedelta(days=7)
        ).scalar() or 0.0

        # Get ET0 from temperature/humidity (simplified)
        latest_temp = self.db.query(SensorReading).filter(
            SensorReading.field_id == field_id,
            SensorReading.sensor_type == "temperature"
        ).order_by(desc(SensorReading.timestamp)).first()

        latest_humidity = self.db.query(SensorReading).filter(
            SensorReading.field_id == field_id,
            SensorReading.sensor_type == "humidity"
        ).order_by(desc(SensorReading.timestamp)).first()

        # Simple ET0 estimation (Hargreaves equation simplified)
        temp = latest_temp.value if latest_temp else 25.0
        humidity = latest_humidity.value if latest_humidity else 65.0
        et0 = self._estimate_et0(temp, humidity)

        # Predict soil moisture over time
        etc = self.calculate_etc(crop_type, et0)
        daily_depletion = etc * 0.8  # Assume 80% of ETc comes from soil moisture

        predictions = []
        dates = []
        moisture = current_moisture

        for day in range(days_ahead + 1):
            predictions.append(round(moisture, 1))
            dates.append(datetime.utcnow() + timedelta(days=day))
            moisture -= daily_depletion
            moisture = max(0, moisture)

        # Determine if irrigation needed
        req = self.calculate_irrigation_requirement(
            field_id=field_id,
            current_soil_moisture=current_moisture,
            crop_type=crop_type,
            et0=et0,
            effective_rainfall=recent_rainfall
        )

        # Find first day when moisture drops below threshold
        target_min = req["target_min"]
        irrigation_date = None
        for i, (date, pred_moisture) in enumerate(zip(dates, predictions)):
            if pred_moisture < target_min:
                irrigation_date = date
                break

        return IrrigationPrediction(
            field_id=field_id,
            field_name=field.name,
            crop_type=crop_type,
            current_soil_moisture=current_moisture,
            predicted_soil_moisture=predictions,
            prediction_dates=dates,
            irrigation_required=req["irrigation_required"],
            recommended_irrigation_mm=req["gross_requirement_mm"],
            recommended_irrigation_date=irrigation_date,
            confidence=0.8,  # Could be improved with ML model
            et0=et0,
            kc=self.crop_coefficients.get(crop_type.lower(), 1.0),
            etc=etc
        )

    def _estimate_et0(self, temp: float, humidity: float) -> float:
        """Estimate reference evapotranspiration (ET0) using simplified Hargreaves"""
        # Simplified: ET0 ≈ 0.0023 * (T + 17.8) * (T_max - T_min)^0.5 * Ra
        # Using average values for simplification
        t_mean = temp
        t_range = 10.0  # Assumed daily temperature range
        ra = 15.0  # Extraterrestrial radiation (MJ/m2/day) - approximate

        et0 = 0.0023 * (t_mean + 17.8) * math.sqrt(t_range) * ra
        return max(0.5, min(10.0, et0))  # Clamp to reasonable range

    def create_irrigation_event(self, event_data: IrrigationEventCreate) -> IrrigationEvent:
        """Record an irrigation event"""
        event = IrrigationEvent(**event_data.model_dump())
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def update_irrigation_event(self, event_id: int, event_data: IrrigationEventUpdate) -> Optional[IrrigationEvent]:
        event = self.db.query(IrrigationEvent).filter(IrrigationEvent.id == event_id).first()
        if not event:
            return None

        for key, value in event_data.model_dump(exclude_unset=True).items():
            if value is not None:
                setattr(event, key, value)

        event.updated_at = datetime.utcnow()
        if event_data.status == IrrigationStatus.COMPLETED and not event.completed_at:
            event.completed_at = datetime.utcnow()
        elif event_data.status == IrrigationStatus.IN_PROGRESS and not event.started_at:
            event.started_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(event)
        return event

    def get_irrigation_events(
        self,
        field_id: Optional[int] = None,
        status: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[IrrigationEvent]:
        query = self.db.query(IrrigationEvent)

        if field_id:
            query = query.filter(IrrigationEvent.field_id == field_id)
        if status:
            query = query.filter(IrrigationEvent.status == status)
        if start_time:
            query = query.filter(IrrigationEvent.created_at >= start_time)
        if end_time:
            query = query.filter(IrrigationEvent.created_at <= end_time)

        return query.order_by(desc(IrrigationEvent.created_at)).offset(skip).limit(limit).all()

    def get_total_irrigation(self, field_id: int, days: int = 30) -> float:
        """Get total irrigation applied in the last N days"""
        cutoff = datetime.utcnow() - timedelta(days=days)
        total = self.db.query(func.sum(IrrigationEvent.water_amount_mm)).filter(
            IrrigationEvent.field_id == field_id,
            IrrigationEvent.status == IrrigationStatus.COMPLETED,
            IrrigationEvent.completed_at >= cutoff
        ).scalar()
        return total or 0.0

    def calculate_water_requirement(self, field_id: int) -> CropWaterRequirement:
        """Calculate comprehensive crop water requirement"""
        field = self.db.query(Field).filter(Field.id == field_id).first()
        if not field:
            raise ValueError("Field not found")

        crop_type = field.crop_type or "wheat"

        # Get latest readings
        latest_moisture = self.db.query(SensorReading).filter(
            SensorReading.field_id == field_id,
            SensorReading.sensor_type == "soil_moisture"
        ).order_by(desc(SensorReading.timestamp)).first()

        latest_temp = self.db.query(SensorReading).filter(
            SensorReading.field_id == field_id,
            SensorReading.sensor_type == "temperature"
        ).order_by(desc(SensorReading.timestamp)).first()

        latest_humidity = self.db.query(SensorReading).filter(
            SensorReading.field_id == field_id,
            SensorReading.sensor_type == "humidity"
        ).order_by(desc(SensorReading.timestamp)).first()

        current_moisture = latest_moisture.value if latest_moisture else 50.0
        temp = latest_temp.value if latest_temp else 25.0
        humidity = latest_humidity.value if latest_humidity else 65.0

        et0 = self._estimate_et0(temp, humidity)
        etc = self.calculate_etc(crop_type, et0)

        # Get recent effective rainfall (last 7 days)
        recent_rainfall = self.db.query(func.sum(SensorReading.value)).filter(
            SensorReading.field_id == field_id,
            SensorReading.sensor_type == "rainfall",
            SensorReading.timestamp >= datetime.utcnow() - timedelta(days=7)
        ).scalar() or 0.0

        # Effective rainfall is typically 70-80% of total
        effective_rainfall = recent_rainfall * 0.75

        req = self.calculate_irrigation_requirement(
            field_id=field_id,
            current_soil_moisture=current_moisture,
            crop_type=crop_type,
            et0=et0,
            effective_rainfall=effective_rainfall
        )

        # Determine growth stage based on planting date
        growth_stage = self._estimate_growth_stage(field)

        # Recommendation text
        if req["irrigation_required"]:
            recommendation = f"Irrigation recommended: Apply {req['gross_requirement_mm']:.1f} mm within 1-2 days"
        elif req["days_until_irrigation"] < 3:
            recommendation = f"Monitor closely: Irrigation likely needed in {req['days_until_irrigation']:.1f} days"
        else:
            recommendation = f"Soil moisture adequate. Next irrigation estimated in {req['days_until_irrigation']:.1f} days"

        return CropWaterRequirement(
            current_soil_moisture=latest_moisture.value if latest_moisture else None,
            field_id=field_id,
            field_name=field.name,
            crop_type=crop_type,
            growth_stage=growth_stage,
            kc=req["kc"],
            et0=req["et0"],
            etc=req["etc"],
            effective_rainfall=round(effective_rainfall, 2),
            irrigation_requirement_mm=req["gross_requirement_mm"],
            irrigation_interval_days=max(1, int(req["days_until_irrigation"])),
            recommendation=recommendation
        )

    def _estimate_growth_stage(self, field: Field) -> Optional[str]:
        """Estimate crop growth stage based on planting date"""
        if not field.planting_date:
            return None

        days_since_planting = (datetime.utcnow() - field.planting_date).days

        # Generic growth stages (crop-specific would be better)
        if days_since_planting < 15:
            return "seeding"
        elif days_since_planting < 45:
            return "vegetative"
        elif days_since_planting < 75:
            return "flowering"
        elif days_since_planting < 105:
            return "fruiting"
        else:
            return "maturity"

    def get_irrigation_efficiency(self, field_id: int, days: int = 30) -> Dict[str, Any]:
        """Analyze irrigation efficiency"""
        events = self.get_irrigation_events(
            field_id=field_id,
            start_time=datetime.utcnow() - timedelta(days=days)
        )

        completed = [e for e in events if e.status == IrrigationStatus.COMPLETED]
        total_water = sum(e.water_amount_mm for e in completed)
        total_duration = sum(e.duration_minutes or 0 for e in completed)

        # Get soil moisture before/after for completed events
        moisture_changes = []
        for event in completed:
            if event.soil_moisture_before is not None and event.soil_moisture_after is not None:
                change = event.soil_moisture_after - event.soil_moisture_before
                moisture_changes.append({
                    "event_id": event.id,
                    "water_mm": event.water_amount_mm,
                    "moisture_change": change,
                    "efficiency": change / event.water_amount_mm if event.water_amount_mm > 0 else 0
                })

        avg_efficiency = np.mean([m["efficiency"] for m in moisture_changes]) if moisture_changes else 0

        return {
            "total_events": len(events),
            "completed_events": len(completed),
            "total_water_applied_mm": round(total_water, 2),
            "total_duration_minutes": total_duration,
            "average_efficiency": round(avg_efficiency, 3),
            "moisture_changes": moisture_changes
        }