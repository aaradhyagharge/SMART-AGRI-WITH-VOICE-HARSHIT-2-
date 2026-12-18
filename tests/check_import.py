"""Run with python -m tests.check_import after installing pgserver."""
import os
import tempfile

import pgserver

# Use a disposable database even when the developer has a live .env.
server = pgserver.get_server(tempfile.mkdtemp(), cleanup_mode="delete")
os.environ["DATABASE_URL"] = server.get_uri()

from fastapi.testclient import TestClient
from app.database import engine
from app.main import app
from app.migrate_legacy import migrate, merge

try:
    fields, _, _, active = merge()
    migrate(True)
    try:
        migrate(True)
    except ValueError as exc:
        assert "empty tables" in str(exc)
    else:
        raise AssertionError("Second import should fail")

    os.environ["BACKEND_API_KEY"] = "integration-test"
    client = TestClient(app)
    origin = {"Origin": "https://example.netlify.app"}
    preflight = client.options("/dashboard/", headers={
        **origin, "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "authorization",
    })
    assert preflight.status_code == 200
    denied = client.get("/dashboard/", headers=origin)
    assert denied.status_code == 401 and "access-control-allow-origin" in denied.headers
    client.auth = ("admin", "integration-test")
    for path in ["/fields/", "/dashboard/", "/alerts/active", "/alerts/?limit=10", "/alerts/counts",
                 "/dashboard/statistics", "/irrigation/events", "/irrigation/water-requirement/field/1",
                 "/dashboard/field/1/timeseries/soil_moisture", "/dashboard/field/1/recommendations",
                 "/dashboard/field/1/irrigation-prediction", "/sensors/readings/field/1/latest"]:
        response = client.get(path)
        print(path, response.status_code)
        response.raise_for_status()
    for path in ["/api/dashboard", "/api/alerts/history?severity=Critical",
                 "/api/alerts/statistics", "/api/history/1", "/api/irrigation/1"]:
        response = client.get(path)
        print(path, response.status_code)
        response.raise_for_status()
    assert client.get("/api/history/1?limit=30").json()
    assert len(client.get("/api/dashboard").json()["fields"]) == len(fields)
    dashboard = client.get("/dashboard/").json()
    assert dashboard["total_fields"] == len(fields)
    assert dashboard["active_alerts"] == len(active)
    created = client.post("/api/fields", json=dict(name="Test", crop="Rice", area=2, soil_type="Clay"))
    created.raise_for_status()
    fid = created.json()["id"]
    client.post("/api/simulate").raise_for_status()
    assert len(client.get(f"/api/history/{fid}").json()) == 2
    client.delete(f"/fields/{fid}").raise_for_status()
finally:
    engine.dispose()
