# ─── Stage 1: Build React dashboard ──────────────────────────────────────────
FROM node:20-slim AS build-dashboard
WORKDIR /app/dashboard
COPY dashboard/package*.json ./
RUN npm ci --silent
COPY dashboard/ .
RUN npm run build

# ─── Stage 2: Python FastAPI backend ─────────────────────────────────────────
FROM python:3.12-slim

WORKDIR /app

# System deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project source
COPY backend/ ./backend/
COPY data/     ./data/
COPY prompts/  ./prompts/
COPY rules/    ./rules/
COPY ai/       ./ai/
COPY .env.example .env.example

# Copy built dashboard into static serving location
COPY --from=build-dashboard /app/dashboard/dist ./dashboard/dist

# Data directory for SQLite (volume-mounted in production)
RUN mkdir -p /app/data

EXPOSE 3001

ENV PYTHONUNBUFFERED=1
ENV DB_PATH=/app/data/netsage.sqlite

CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "3001"]
