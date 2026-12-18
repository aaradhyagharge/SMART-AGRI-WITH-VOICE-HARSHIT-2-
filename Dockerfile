FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd -m appuser && mkdir models && chown appuser models
COPY app/ ./app/
COPY services/anomaly.py services/irrigation.py ./services/
COPY config.yaml .
USER appuser
EXPOSE 10000
CMD ["sh", "-c", "test -n \"$DATABASE_URL\" || { echo 'DATABASE_URL is required' >&2; exit 1; }; exec python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
