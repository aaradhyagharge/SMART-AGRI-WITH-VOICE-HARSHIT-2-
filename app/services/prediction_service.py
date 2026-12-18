"""Machine learning prediction and historical analysis service"""
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import joblib
import os
import warnings
warnings.filterwarnings('ignore')

from app.models import Field, SensorReading, CropRecommendation
from app.schemas import HistoricalAnalysis, TimeSeriesData
from app.config import settings


class PredictionService:
    """Service for ML-based predictions and historical data analysis"""

    def __init__(self, db: Session):
        self.db = db
        self.model_path = getattr(settings, 'prediction_model_path', "./models")
        self.retrain_interval_days = getattr(settings, 'prediction_retrain_interval_days', 7)
        self.forecast_horizon_days = getattr(settings, 'prediction_forecast_horizon_days', 7)
        self.features = getattr(settings, 'prediction_features', ["soil_moisture", "temperature", "humidity", "rainfall", "field_id", "crop_type", "day_of_year"])
        self.scaler = StandardScaler()
        self.models = {}
        os.makedirs(self.model_path, exist_ok=True)

    def prepare_training_data(
        self,
        field_id: int,
        target_sensor: str = "soil_moisture",
        days_back: int = 90
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Prepare training data for ML models"""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=days_back)

        # Get all sensor readings for the field
        readings = self.db.query(SensorReading).filter(
            SensorReading.field_id == field_id,
            SensorReading.timestamp >= start_time,
            SensorReading.timestamp <= end_time
        ).order_by(SensorReading.timestamp).all()

        if len(readings) < 50:
            return np.array([]), np.array([])

        # Convert to DataFrame
        df = pd.DataFrame([{
            'timestamp': r.timestamp,
            'sensor_type': r.sensor_type,
            'value': r.value
        } for r in readings])

        # Pivot to wide format
        df_pivot = df.pivot_table(
            index='timestamp',
            columns='sensor_type',
            values='value',
            aggfunc='mean'
        ).reset_index()

        # Ensure all sensor types exist
        for st in ['soil_moisture', 'temperature', 'humidity', 'rainfall']:
            if st not in df_pivot.columns:
                df_pivot[st] = np.nan

        # Interpolate missing values
        df_pivot = df_pivot.interpolate(method='time').ffill().bfill()

        # Add time features
        df_pivot['hour'] = df_pivot['timestamp'].dt.hour
        df_pivot['day_of_year'] = df_pivot['timestamp'].dt.dayofyear
        df_pivot['day_of_week'] = df_pivot['timestamp'].dt.dayofweek
        df_pivot['month'] = df_pivot['timestamp'].dt.month

        # Add lag features
        for lag in [1, 2, 3, 6, 12, 24]:
            for col in ['soil_moisture', 'temperature', 'humidity', 'rainfall']:
                df_pivot[f'{col}_lag_{lag}'] = df_pivot[col].shift(lag)

        # Add rolling statistics
        for window in [6, 12, 24, 48]:
            for col in ['soil_moisture', 'temperature', 'humidity']:
                df_pivot[f'{col}_rolling_mean_{window}'] = df_pivot[col].rolling(window=window, min_periods=1).mean()
                df_pivot[f'{col}_rolling_std_{window}'] = df_pivot[col].rolling(window=window, min_periods=1).std()

        # Target: next soil moisture value
        df_pivot['target'] = df_pivot[target_sensor].shift(-1)

        # Drop NaN
        df_clean = df_pivot.dropna()

        if len(df_clean) < 20:
            return np.array([]), np.array([])

        # Features and target
        feature_cols = [c for c in df_clean.columns if c not in ['timestamp', 'target']]
        X = df_clean[feature_cols].values
        y = df_clean['target'].values

        return X, y

    def train_model(
        self,
        field_id: int,
        target_sensor: str = "soil_moisture",
        model_type: str = "random_forest"
    ) -> Dict[str, Any]:
        """Train a prediction model for a field"""
        X, y = self.prepare_training_data(field_id, target_sensor)

        if len(X) == 0:
            return {"success": False, "error": "Insufficient data for training"}

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, shuffle=False
        )

        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)

        # Select model
        if model_type == "random_forest":
            model = RandomForestRegressor(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
        elif model_type == "gradient_boosting":
            model = GradientBoostingRegressor(n_estimators=100, max_depth=5, random_state=42)
        else:
            model = LinearRegression()

        # Train
        model.fit(X_train_scaled, y_train)

        # Evaluate
        y_pred = model.predict(X_test_scaled)
        mae = mean_absolute_error(y_test, y_pred)
        mse = mean_squared_error(y_test, y_pred)
        rmse = np.sqrt(mse)
        r2 = r2_score(y_test, y_pred)

        # Save model
        model_filename = f"field_{field_id}_{target_sensor}_{model_type}.joblib"
        scaler_filename = f"field_{field_id}_{target_sensor}_scaler.joblib"
        joblib.dump(model, os.path.join(self.model_path, model_filename))
        joblib.dump(self.scaler, os.path.join(self.model_path, scaler_filename))

        self.models[f"{field_id}_{target_sensor}"] = model

        return {
            "success": True,
            "model_type": model_type,
            "mae": round(mae, 4),
            "mse": round(mse, 4),
            "rmse": round(rmse, 4),
            "r2": round(r2, 4),
            "train_samples": len(X_train),
            "test_samples": len(X_test),
            "model_path": model_filename
        }

    def load_model(self, field_id: int, target_sensor: str = "soil_moisture", model_type: str = "random_forest") -> bool:
        """Load a trained model"""
        model_filename = f"field_{field_id}_{target_sensor}_{model_type}.joblib"
        scaler_filename = f"field_{field_id}_{target_sensor}_scaler.joblib"

        model_path = os.path.join(self.model_path, model_filename)
        scaler_path = os.path.join(self.model_path, scaler_filename)

        if not os.path.exists(model_path) or not os.path.exists(scaler_path):
            return False

        self.models[f"{field_id}_{target_sensor}"] = joblib.load(model_path)
        self.scaler = joblib.load(scaler_path)
        return True

    def predict_soil_moisture(
        self,
        field_id: int,
        hours_ahead: int = 24,
        target_sensor: str = "soil_moisture"
    ) -> Dict[str, Any]:
        """Predict soil moisture for the next N hours"""
        # Try to load existing model
        model_key = f"{field_id}_{target_sensor}"
        if model_key not in self.models:
            if not self.load_model(field_id, target_sensor):
                # Train new model
                result = self.train_model(field_id, target_sensor)
                if not result["success"]:
                    return {"success": False, "error": "Could not train model"}

        model = self.models[model_key]

        # Get latest data for prediction
        latest_readings = {}
        for st in ['soil_moisture', 'temperature', 'humidity', 'rainfall']:
            reading = self.db.query(SensorReading).filter(
                SensorReading.field_id == field_id,
                SensorReading.sensor_type == st
            ).order_by(desc(SensorReading.timestamp)).first()
            latest_readings[st] = reading.value if reading else None

        if any(v is None for v in latest_readings.values()):
            return {"success": False, "error": "Missing sensor data for prediction"}

        # Prepare features for prediction (simplified - use latest values)
        # In practice, you'd need the full feature vector matching training
        # This is a simplified version
        current_moisture = latest_readings['soil_moisture']

        # Simple persistence + trend prediction for demonstration
        # Get recent trend
        recent = self.db.query(SensorReading).filter(
            SensorReading.field_id == field_id,
            SensorReading.sensor_type == target_sensor,
            SensorReading.timestamp >= datetime.utcnow() - timedelta(hours=24)
        ).order_by(SensorReading.timestamp).all()

        if len(recent) >= 2:
            values = [r.value for r in recent]
            trend = (values[-1] - values[0]) / len(values)
        else:
            trend = 0

        # Predict
        predictions = []
        timestamps = []
        moisture = current_moisture

        for h in range(1, hours_ahead + 1):
            # Add trend with some noise decay
            moisture += trend * 0.9 ** h
            # Add daily cycle effect
            hour = (datetime.utcnow() + timedelta(hours=h)).hour
            daily_effect = 2 * np.sin(2 * np.pi * (hour - 6) / 24)  # Peak at midday
            moisture += daily_effect * 0.1
            moisture = max(0, min(100, moisture))
            predictions.append(round(moisture, 2))
            timestamps.append(datetime.utcnow() + timedelta(hours=h))

        return {
            "success": True,
            "field_id": field_id,
            "target_sensor": target_sensor,
            "current_value": current_moisture,
            "predictions": predictions,
            "timestamps": timestamps,
            "hours_ahead": hours_ahead,
            "trend": "increasing" if trend > 0.1 else "decreasing" if trend < -0.1 else "stable"
        }

    def analyze_historical_data(
        self,
        field_id: int,
        sensor_type: str,
        days: int = 30
    ) -> HistoricalAnalysis:
        """Perform statistical analysis on historical sensor data"""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=days)

        readings = self.db.query(SensorReading).filter(
            SensorReading.field_id == field_id,
            SensorReading.sensor_type == sensor_type,
            SensorReading.timestamp >= start_time,
            SensorReading.timestamp <= end_time
        ).order_by(SensorReading.timestamp).all()

        if not readings:
            return HistoricalAnalysis(
                field_id=field_id,
                field_name="Unknown",
                sensor_type=sensor_type,
                period_start=start_time,
                period_end=end_time,
                mean=0, median=0, std=0, min=0, max=0,
                trend="no_data",
                anomalies=[]
            )

        values = np.array([r.value for r in readings])
        timestamps = [r.timestamp for r in readings]

        field = self.db.query(Field).filter(Field.id == field_id).first()

        # Basic statistics
        mean_val = float(np.mean(values))
        median_val = float(np.median(values))
        std_val = float(np.std(values))
        min_val = float(np.min(values))
        max_val = float(np.max(values))

        # Trend detection using linear regression
        x = np.arange(len(values)).reshape(-1, 1)
        y = values.reshape(-1, 1)
        lr = LinearRegression()
        lr.fit(x, y)
        slope = lr.coef_[0][0]

        if slope > 0.01:
            trend = "increasing"
        elif slope < -0.01:
            trend = "decreasing"
        else:
            trend = "stable"

        # Anomaly detection (simple z-score method)
        z_scores = np.abs((values - mean_val) / (std_val + 1e-8))
        anomaly_indices = np.where(z_scores > 3)[0]
        anomalies = []
        for idx in anomaly_indices:
            anomalies.append({
                "timestamp": timestamps[idx].isoformat(),
                "value": float(values[idx]),
                "z_score": float(z_scores[idx]),
                "type": "high" if values[idx] > mean_val else "low"
            })

        return HistoricalAnalysis(
            field_id=field_id,
            field_name=field.name if field else "Unknown",
            sensor_type=sensor_type,
            period_start=start_time,
            period_end=end_time,
            mean=round(mean_val, 2),
            median=round(median_val, 2),
            std=round(std_val, 2),
            min=round(min_val, 2),
            max=round(max_val, 2),
            trend=trend,
            anomalies=anomalies
        )

    def get_time_series_data(
        self,
        field_id: int,
        sensor_type: str,
        hours: int = 24,
        max_points: int = 500
    ) -> TimeSeriesData:
        """Get time series data for charting"""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours)

        readings = self.db.query(SensorReading).filter(
            SensorReading.field_id == field_id,
            SensorReading.sensor_type == sensor_type,
            SensorReading.timestamp >= start_time,
            SensorReading.timestamp <= end_time
        ).order_by(SensorReading.timestamp).all()

        # Downsample if too many points
        if len(readings) > max_points:
            step = len(readings) // max_points + 1
            readings = readings[::step]

        field = self.db.query(Field).filter(Field.id == field_id).first()
        unit = readings[0].unit if readings else ""

        return TimeSeriesData(
            field_id=field_id,
            sensor_type=sensor_type,
            timestamps=[r.timestamp for r in readings],
            values=[r.value for r in readings],
            unit=unit
        )

    def compare_fields(
        self,
        field_ids: List[int],
        sensor_type: str,
        days: int = 30
    ) -> Dict[str, Any]:
        """Compare sensor readings across multiple fields"""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=days)

        results = {}
        for field_id in field_ids:
            readings = self.db.query(SensorReading).filter(
                SensorReading.field_id == field_id,
                SensorReading.sensor_type == sensor_type,
                SensorReading.timestamp >= start_time,
                SensorReading.timestamp <= end_time
            ).order_by(SensorReading.timestamp).all()

            if readings:
                values = [r.value for r in readings]
                field = self.db.query(Field).filter(Field.id == field_id).first()
                results[field_id] = {
                    "field_name": field.name if field else f"Field {field_id}",
                    "count": len(values),
                    "mean": round(np.mean(values), 2),
                    "median": round(np.median(values), 2),
                    "std": round(np.std(values), 2),
                    "min": round(np.min(values), 2),
                    "max": round(np.max(values), 2),
                    "latest": round(values[-1], 2),
                    "timestamps": [r.timestamp.isoformat() for r in readings],
                    "values": values
                }
            else:
                field = self.db.query(Field).filter(Field.id == field_id).first()
                results[field_id] = {
                    "field_name": field.name if field else f"Field {field_id}",
                    "count": 0,
                    "error": "No data available"
                }

        return {
            "sensor_type": sensor_type,
            "period_days": days,
            "fields": results,
            "comparison_timestamp": datetime.utcnow().isoformat()
        }

    def get_crop_recommendations(self, field_id: int) -> List[Dict[str, Any]]:
        """Get crop-specific recommendations based on current conditions"""
        field = self.db.query(Field).filter(Field.id == field_id).first()
        if not field:
            return []

        crop_type = field.crop_type or "wheat"

        # Get latest readings
        latest = {}
        for st in ['soil_moisture', 'temperature', 'humidity', 'rainfall']:
            reading = self.db.query(SensorReading).filter(
                SensorReading.field_id == field_id,
                SensorReading.sensor_type == st
            ).order_by(desc(SensorReading.timestamp)).first()
            latest[st] = reading.value if reading else None

        # Get crop recommendation from database
        crop_rec = self.db.query(CropRecommendation).filter(
            CropRecommendation.field_id == field_id,
            CropRecommendation.crop_type == crop_type
        ).first()

        recommendations = []

        # Soil moisture recommendation
        if latest['soil_moisture'] is not None:
            target_min = crop_rec.recommended_soil_moisture_min if crop_rec else 40
            target_max = crop_rec.recommended_soil_moisture_max if crop_rec else 70

            if latest['soil_moisture'] < target_min:
                recommendations.append({
                    "parameter": "soil_moisture",
                    "current": latest['soil_moisture'],
                    "target_range": f"{target_min}-{target_max}%",
                    "status": "below_optimal",
                    "action": f"Increase irrigation to raise soil moisture to {target_min}-{target_max}%",
                    "priority": "high" if latest['soil_moisture'] < target_min * 0.7 else "medium"
                })
            elif latest['soil_moisture'] > target_max:
                recommendations.append({
                    "parameter": "soil_moisture",
                    "current": latest['soil_moisture'],
                    "target_range": f"{target_min}-{target_max}%",
                    "status": "above_optimal",
                    "action": f"Reduce irrigation, allow soil to dry to {target_min}-{target_max}%",
                    "priority": "medium"
                })
            else:
                recommendations.append({
                    "parameter": "soil_moisture",
                    "current": latest['soil_moisture'],
                    "target_range": f"{target_min}-{target_max}%",
                    "status": "optimal",
                    "action": "Maintain current irrigation schedule",
                    "priority": "low"
                })

        # Temperature recommendation
        if latest['temperature'] is not None:
            target_min = crop_rec.recommended_temperature_min if crop_rec else 15
            target_max = crop_rec.recommended_temperature_max if crop_rec else 30

            if latest['temperature'] > target_max:
                recommendations.append({
                    "parameter": "temperature",
                    "current": latest['temperature'],
                    "target_range": f"{target_min}-{target_max}°C",
                    "status": "high",
                    "action": "Consider shade nets or increased irrigation for cooling",
                    "priority": "medium"
                })
            elif latest['temperature'] < target_min:
                recommendations.append({
                    "parameter": "temperature",
                    "current": latest['temperature'],
                    "target_range": f"{target_min}-{target_max}°C",
                    "status": "low",
                    "action": "Consider protective covers if frost risk",
                    "priority": "medium"
                })

        # Humidity recommendation
        if latest['humidity'] is not None:
            target_min = crop_rec.recommended_humidity_min if crop_rec else 40
            target_max = crop_rec.recommended_humidity_max if crop_rec else 80

            if latest['humidity'] > target_max:
                recommendations.append({
                    "parameter": "humidity",
                    "current": latest['humidity'],
                    "target_range": f"{target_min}-{target_max}%",
                    "status": "high",
                    "action": "Improve ventilation, reduce irrigation frequency",
                    "priority": "medium"
                })

        return recommendations