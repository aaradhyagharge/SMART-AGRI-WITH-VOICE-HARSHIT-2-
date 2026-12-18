# SmartFarm Flask API

Railway builds the Dockerfile from this branch. Set DATABASE_URL to the Supabase PostgreSQL session pooler URI and BACKEND_API_KEY to the admin password. The API uses the existing agri schema. It does not import the ZIP databases or recreate production tables.

For local development, install requirements.txt in a Python 3.11 virtual environment, configure .env and run python app.py. The API listens on port 5000 by default. The dashboard is deployed separately from the frontend branch.

GET /health checks database connectivity. The /api endpoints require HTTP Basic authentication with username admin. POST /api/simulate writes one simulated snapshot per active field with four active sensors. Removing a field archives it.

Install pgserver in the test environment and run python check_api.py for an isolated PostgreSQL smoke test.
