"""
Background task scheduler for Smart Agriculture system.
Handles periodic sensor simulation, alert checking, model retraining, and maintenance tasks.
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.services.sensor_service import SensorService
from app.services.alert_service import AlertService
from app.services.prediction_service import PredictionService
from app.models import Field

logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler: Optional[AsyncIOScheduler] = None


def get_db() -> Session:
    """Get database session."""
    return SessionLocal()


async def simulate_sensor_readings():
    """Simulate sensor readings for all active fields."""
    logger.info("Running scheduled sensor simulation...")
    db = get_db()
    try:
        sensor_service = SensorService(db)
        fields = db.query(Field).filter(Field.is_active == True).all()

        for field in fields:
            try:
                await sensor_service.simulate_field_readings(field.id)
                logger.debug(f"Simulated readings for field {field.id}")
            except Exception as e:
                logger.error(f"Error simulating readings for field {field.id}: {e}")

        db.commit()
        logger.info(f"Completed sensor simulation for {len(fields)} fields")
    except Exception as e:
        logger.error(f"Error in sensor simulation job: {e}")
        db.rollback()
    finally:
        db.close()


async def check_alerts():
    """Check and create alerts based on sensor thresholds."""
    logger.info("Running scheduled alert check...")
    db = get_db()
    try:
        alert_service = AlertService(db)

        # Check threshold-based alerts
        new_alerts = await alert_service.check_threshold_alerts()

        # Check for offline sensors
        offline_alerts = await alert_service.check_offline_sensors()

        total_new = len(new_alerts) + len(offline_alerts)
        if total_new > 0:
            logger.info(f"Created {total_new} new alerts ({len(new_alerts)} threshold, {len(offline_alerts)} offline)")
        else:
            logger.debug("No new alerts created")

        db.commit()
    except Exception as e:
        logger.error(f"Error in alert check job: {e}")
        db.rollback()
    finally:
        db.close()


async def retrain_prediction_models():
    """Retrain ML prediction models for fields with sufficient data."""
    logger.info("Running scheduled model retraining...")
    db = get_db()
    try:
        prediction_service = PredictionService(db)
        fields = db.query(Field).filter(Field.is_active == True).all()

        retrained = 0
        for field in fields:
            try:
                # Only retrain if field has enough readings (e.g., > 100 readings)
                from sqlalchemy import func
                from app.models import SensorReading, Sensor

                reading_count = db.query(func.count(SensorReading.id)).join(Sensor).filter(
                    Sensor.field_id == field.id
                ).scalar()

                if reading_count and reading_count >= 100:
                    # Train models for this field
                    results = await prediction_service.train_field_models(field.id, sensor_type='soil_moisture')
                    logger.info(f"Retrained models for field {field.id}: {results}")
                    retrained += 1
                else:
                    logger.debug(f"Field {field.id} has insufficient data ({reading_count} readings) for model training")
            except Exception as e:
                logger.error(f"Error retraining models for field {field.id}: {e}")

        logger.info(f"Completed model retraining for {retrained} fields")
    except Exception as e:
        logger.error(f"Error in model retraining job: {e}")
    finally:
        db.close()


async def cleanup_old_data():
    """Clean up old sensor readings and resolved alerts based on retention policy."""
    logger.info("Running scheduled data cleanup...")
    db = get_db()
    try:
        from sqlalchemy import func
        from app.models import SensorReading, Alert

        # Delete sensor readings older than retention period
        retention_days = getattr(settings, 'dashboard_max_data_points', 365)  # Using as proxy for retention
        cutoff_date = datetime.utcnow() - timedelta(days=retention_days)

        deleted_readings = db.query(SensorReading).filter(
            SensorReading.timestamp < cutoff_date
        ).delete(synchronize_session=False)

        # Delete resolved alerts older than 30 days
        alert_cutoff = datetime.utcnow() - timedelta(days=30)
        deleted_alerts = db.query(Alert).filter(
            Alert.is_resolved == True,
            Alert.resolved_at < alert_cutoff
        ).delete(synchronize_session=False)

        db.commit()
        logger.info(f"Cleaned up {deleted_readings} old readings and {deleted_alerts} old alerts")
    except Exception as e:
        logger.error(f"Error in data cleanup job: {e}")
        db.rollback()
    finally:
        db.close()


async def generate_daily_irrigation_schedules():
    """Generate daily irrigation schedules based on predictions."""
    logger.info("Generating daily irrigation schedules...")
    db = get_db()
    try:
        from app.services.irrigation_service import IrrigationService

        irrigation_service = IrrigationService(db)
        fields = db.query(Field).filter(Field.is_active == True).all()

        for field in fields:
            try:
                # Generate schedule for next 7 days
                end_date = datetime.utcnow() + timedelta(days=7)
                schedules = await irrigation_service.generate_irrigation_schedule(
                    field.id,
                    datetime.utcnow(),
                    end_date
                )
                logger.debug(f"Generated {len(schedules)} irrigation schedules for field {field.id}")
            except Exception as e:
                logger.error(f"Error generating schedules for field {field.id}: {e}")

        db.commit()
        logger.info("Completed daily irrigation schedule generation")
    except Exception as e:
        logger.error(f"Error in schedule generation job: {e}")
        db.rollback()
    finally:
        db.close()


async def send_pending_notifications():
    """Send pending alert notifications via email/webhook."""
    logger.info("Checking for pending notifications...")
    db = get_db()
    try:
        # This would integrate with email/webhook services
        # For now, just log
        logger.debug("Notification sending not yet implemented")
    except Exception as e:
        logger.error(f"Error in notification job: {e}")
    finally:
        db.close()


def init_scheduler() -> AsyncIOScheduler:
    """Initialize and configure the background scheduler."""
    global scheduler

    if scheduler is not None:
        logger.warning("Scheduler already initialized")
        return scheduler

    scheduler = AsyncIOScheduler(
        timezone='UTC',
        job_defaults={
            'coalesce': True,
            'max_instances': 1,
            'misfire_grace_time': 300
        }
    )

    # Sensor simulation - every N seconds (from config)
    interval_seconds = settings.sensor_reading_interval_seconds
    scheduler.add_job(
        simulate_sensor_readings,
        IntervalTrigger(seconds=interval_seconds),
        id='sensor_simulation',
        name='Simulate Sensor Readings',
        replace_existing=True
    )

    # Alert checking - every 60 seconds
    scheduler.add_job(
        check_alerts,
        IntervalTrigger(seconds=60),
        id='alert_check',
        name='Check Alert Thresholds',
        replace_existing=True
    )

    # Model retraining - daily at 2 AM
    scheduler.add_job(
        retrain_prediction_models,
        CronTrigger(hour=2, minute=0),
        id='model_retraining',
        name='Retrain Prediction Models',
        replace_existing=True
    )

    # Data cleanup - daily at 3 AM
    scheduler.add_job(
        cleanup_old_data,
        CronTrigger(hour=3, minute=0),
        id='data_cleanup',
        name='Cleanup Old Data',
        replace_existing=True
    )

    # Irrigation schedule generation - daily at 5 AM
    scheduler.add_job(
        generate_daily_irrigation_schedules,
        CronTrigger(hour=5, minute=0),
        id='schedule_generation',
        name='Generate Irrigation Schedules',
        replace_existing=True
    )

    # Notification sending - every 5 minutes
    scheduler.add_job(
        send_pending_notifications,
        IntervalTrigger(minutes=5),
        id='notifications',
        name='Send Pending Notifications',
        replace_existing=True
    )

    logger.info("Scheduler initialized with jobs:")
    for job in scheduler.get_jobs():
        logger.info(f"  - {job.name} ({job.id}): {job.trigger}")

    return scheduler


def start_scheduler():
    """Start the scheduler."""
    global scheduler
    if scheduler is None:
        scheduler = init_scheduler()

    if not scheduler.running:
        scheduler.start()
        logger.info("Scheduler started")
    else:
        logger.warning("Scheduler already running")


def stop_scheduler():
    """Stop the scheduler."""
    global scheduler
    if scheduler and scheduler.running:
        scheduler.shutdown(wait=True)
        logger.info("Scheduler stopped")
    scheduler = None


async def run_manual_job(job_name: str):
    """Run a specific job manually."""
    job_map = {
        'sensor_simulation': simulate_sensor_readings,
        'alert_check': check_alerts,
        'model_retraining': retrain_prediction_models,
        'data_cleanup': cleanup_old_data,
        'schedule_generation': generate_daily_irrigation_schedules,
        'notifications': send_pending_notifications,
    }

    if job_name not in job_map:
        raise ValueError(f"Unknown job: {job_name}")

    logger.info(f"Running manual job: {job_name}")
    await job_map[job_name]()
    logger.info(f"Completed manual job: {job_name}")


# Lifespan context manager for FastAPI
@asynccontextmanager
async def scheduler_lifespan(app):
    """FastAPI lifespan handler for scheduler."""
    start_scheduler()
    yield
    stop_scheduler()