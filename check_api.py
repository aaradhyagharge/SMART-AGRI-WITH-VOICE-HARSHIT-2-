"""Exercise the dashboard against a disposable PostgreSQL database."""

import os
import tempfile
import pgserver

server = pgserver.get_server(tempfile.mkdtemp(), cleanup_mode="delete")
os.environ.update(DATABASE_URL=server.get_uri(), BACKEND_API_KEY="test-password")
from app import app
from database import engine, Base
from sqlalchemy.schema import CreateSchema

app.testing = True
with engine.begin() as conn:
    conn.execute(CreateSchema("agri"))
    Base.metadata.create_all(conn)

client = app.test_client()
auth = ("admin", "test-password")
origin = {"Origin": "https://example.netlify.app"}
assert client.get("/health").status_code == 200
assert client.get("/api/dashboard", headers=origin).status_code == 401
preflight = client.options(
    "/api/dashboard",
    headers={
        **origin,
        "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "authorization",
    },
)
assert (
    preflight.status_code == 204 and "Access-Control-Allow-Origin" in preflight.headers
)
response = client.post(
    "/api/fields",
    auth=auth,
    json={"name": "Test", "crop": "Wheat", "area": 2.5, "soil_type": "Loamy"},
)
assert response.status_code == 201
for _ in range(10):
    assert client.post("/api/simulate", auth=auth).status_code == 200
for path in [
    "dashboard",
    "fields",
    "anomalies",
    "anomalies/1",
    "alerts/history",
    "alerts/statistics",
    "irrigation/1",
    "history/1",
    "predict/irrigation/1",
    "predict/water/1",
    "predict/recommendations/1",
    "predict/patterns/1",
    "predict/summary",
]:
    response = client.get("/api/" + path, auth=auth)
    print(path, response.status_code)
    assert response.status_code == 200
assert len(client.get("/api/history/1", auth=auth).json) == 11
assert client.delete("/api/fields/1", auth=auth).status_code == 200
assert not client.get("/api/dashboard", auth=auth).json["fields"]
engine.dispose()
