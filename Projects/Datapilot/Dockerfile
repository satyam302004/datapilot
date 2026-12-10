# DataPilot AI — single-container image.
# Serves the FastAPI backend and the static SPA frontend from one process.
FROM python:3.12-slim

WORKDIR /app

# libgomp1: OpenMP runtime needed by lightgbm/xgboost at import time even
# though their wheels are prebuilt. curl: used by the compose healthcheck.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
COPY frontend ./frontend
COPY alembic ./alembic
COPY alembic.ini .
COPY sample_data ./sample_data

ENV PYTHONUNBUFFERED=1
EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=5 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
