# ─────────────────────────────────────────────────────────────────────────────
# knx-bridge/Dockerfile 
# ─────────────────────────────────────────────────────────────────────────────
# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir uvicorn[standard] fastapi xknx pydantic PyYAML
WORKDIR /app
COPY app /app/app
COPY config /app/config
ENV CONFIG_FILE=/app/config/config.yml
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]


