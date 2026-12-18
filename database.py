"""Shared PostgreSQL connection to the existing Supabase agri schema."""

import os
from dotenv import load_dotenv
from sqlalchemy import MetaData, create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()
url = make_url(os.environ["DATABASE_URL"])
if url.get_backend_name() != "postgresql":
    raise ValueError("DATABASE_URL must be a PostgreSQL connection string")
if url.host and url.host.endswith((".supabase.co", ".supabase.com")):
    if url.query.get("sslmode") not in ("verify-ca", "verify-full"):
        url = url.update_query_dict({"sslmode": "require"})
engine = create_engine(
    url,
    pool_size=3,
    max_overflow=2,
    pool_pre_ping=True,
    hide_parameters=True,
    connect_args={"connect_timeout": 10},
)
Session = sessionmaker(bind=engine)
Base = declarative_base(metadata=MetaData(schema="agri"))
