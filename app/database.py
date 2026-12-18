"""Database configuration and session management"""
from sqlalchemy import MetaData, create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.schema import CreateSchema
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

url = make_url(settings.database_url)
if url.drivername == "postgres":
    url = url.set(drivername="postgresql")
postgres = url.get_backend_name() == "postgresql"
if postgres and url.host and url.host.endswith((".supabase.co", ".supabase.com")):
    if url.port == 6543:
        raise ValueError("Use the Supabase session pooler or direct connection on port 5432")
    if url.query.get("sslmode") not in ("require", "verify-ca", "verify-full"):
        url = url.update_query_dict({"sslmode": "require"})

engine = create_engine(
    url,
    echo=settings.database_echo,
    pool_pre_ping=True,
    hide_parameters=True,
    **({"pool_size": 3, "max_overflow": 2, "connect_args": {"connect_timeout": 10}}
       if postgres else {"connect_args": {"check_same_thread": False}})
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base(metadata=MetaData(schema="agri" if postgres else None))


def get_db():
    """Dependency for getting database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Initialize database tables"""
    from app.models import Field, Sensor, SensorReading, IrrigationEvent, Alert, CropRecommendation
    with engine.begin() as conn:
        if postgres:
            conn.execute(CreateSchema("agri", if_not_exists=True))
        Base.metadata.create_all(bind=conn)
