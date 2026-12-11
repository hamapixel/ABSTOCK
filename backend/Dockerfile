# syntax=docker/dockerfile:1
FROM python:3.12-slim-trixie
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DEFAULT_TIMEOUT=180 PIP_RETRIES=10 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends postgresql-client-17 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip,sharing=locked pip install --timeout 180 --retries 10 -r requirements.txt && useradd --create-home app
COPY . .
RUN mkdir -p /app/backups && chown app:app /app/backups && chmod 700 /app/backups
USER app
EXPOSE 8000
