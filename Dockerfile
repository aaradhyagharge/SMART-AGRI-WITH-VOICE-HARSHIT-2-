FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m appuser
COPY app.py database.py models.py ./
COPY services/ ./services/
USER appuser
CMD ["sh","-c","exec gunicorn --bind 0.0.0.0:${PORT:-5000} --threads 4 --timeout 90 app:app"]
