"""Configuration management for Smart Agriculture System"""
import yaml
from pathlib import Path
from typing import Any, Dict, List
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from config.yaml and environment variables"""

    # App settings
    app_name: str = "Smart Agriculture Monitoring System"
    app_version: str = "1.0.0"
    app_debug: bool = True
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    # Database
    database_url: str = "sqlite:///./smart_agriculture.db"
    database_echo: bool = False

    # Redis
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0

    # Sensor settings
    sensor_reading_interval_seconds: int = 300

    # Thresholds
    sensor_thresholds_soil_moisture_min: float = 20.0
    sensor_thresholds_soil_moisture_max: float = 80.0
    sensor_thresholds_soil_moisture_critical_min: float = 10.0
    sensor_thresholds_soil_moisture_critical_max: float = 90.0

    sensor_thresholds_temperature_min: float = 10.0
    sensor_thresholds_temperature_max: float = 35.0
    sensor_thresholds_temperature_critical_min: float = 5.0
    sensor_thresholds_temperature_critical_max: float = 40.0

    sensor_thresholds_humidity_min: float = 30.0
    sensor_thresholds_humidity_max: float = 85.0
    sensor_thresholds_humidity_critical_min: float = 20.0
    sensor_thresholds_humidity_critical_max: float = 95.0

    sensor_thresholds_rainfall_min: float = 0.0
    sensor_thresholds_rainfall_max: float = 50.0
    sensor_thresholds_rainfall_critical_min: float = 0.0
    sensor_thresholds_rainfall_critical_max: float = 100.0

    # Irrigation
    irrigation_crop_coefficients_wheat: float = 1.15
    irrigation_crop_coefficients_rice: float = 1.20
    irrigation_crop_coefficients_maize: float = 1.20
    irrigation_crop_coefficients_soybean: float = 1.15
    irrigation_crop_coefficients_cotton: float = 0.95
    irrigation_crop_coefficients_tomato: float = 1.15
    irrigation_crop_coefficients_potato: float = 1.15
    irrigation_crop_coefficients_onion: float = 1.05
    irrigation_crop_coefficients_carrot: float = 1.05
    irrigation_crop_coefficients_lettuce: float = 1.00
    irrigation_default_crop: str = "wheat"
    irrigation_efficiency_factor: float = 0.85
    irrigation_et0_default: float = 5.0

    # Alert
    alert_enabled: bool = True
    alert_channels: List[str] = ["email", "websocket", "log"]
    alert_severity_levels: List[str] = ["info", "warning", "critical"]
    alert_cooldown_minutes: int = 30

    # Prediction
    prediction_model_path: str = "./models"
    prediction_retrain_interval_days: int = 7
    prediction_forecast_horizon_days: int = 7
    prediction_features: List[str] = ["soil_moisture", "temperature", "humidity", "rainfall", "field_id", "crop_type", "day_of_year"]

    # Dashboard
    dashboard_refresh_interval_seconds: int = 30
    dashboard_default_time_range_hours: int = 24
    dashboard_max_data_points: int = 1000

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "allow"  # Allow extra fields from flattened YAML


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    # Load from config.yaml if exists
    config_path = Path("config.yaml")
    if config_path.exists():
        with open(config_path, "r") as f:
            yaml_config = yaml.safe_load(f)
            if yaml_config:
                # Flatten nested config for pydantic settings
                flat_config = _flatten_config(yaml_config)
                return Settings(**flat_config)
    return Settings()


def _flatten_config(config: Dict[str, Any], prefix: str = "") -> Dict[str, Any]:
    """Flatten nested dictionary for pydantic settings"""
    flat = {}
    for key, value in config.items():
        new_key = f"{prefix}{key}" if prefix else key
        if isinstance(value, dict):
            flat.update(_flatten_config(value, f"{new_key}_"))
        elif isinstance(value, list):
            flat[new_key] = value
        else:
            flat[new_key] = value
    return flat


# Global settings instance
settings = get_settings()