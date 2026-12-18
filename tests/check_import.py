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

    client = TestClient(app)
    for path in ["/fields/", "/dashboard/", "/alerts/active", "/sensors/readings/field/1/latest"]:
        response = client.get(path)
        print(path, response.status_code)
        response.raise_for_status()
    dashboard = client.get("/dashboard/").json()
    assert dashboard["total_fields"] == len(fields)
    assert dashboard["active_alerts"] == len(active)
finally:
    engine.dispose()
