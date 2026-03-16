# ═══════════════════════════════════════════════════════════
# DataForge AI — Shared Python Base Image
# Used by: API Server, Celery Worker, Flower
# Eliminates duplicate apt-get + pip install (~100s savings)
# ═══════════════════════════════════════════════════════════

ARG PYTHON_VERSION=3.12.0
FROM python:${PYTHON_VERSION}-slim

LABEL maintainer="DataForge AI Team"
LABEL description="DataForge AI - DASM Shared Base Image"

# ── Environment ────────────────────────────────────────────
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# ── System Dependencies (built once, shared by api + worker) ──
# ✅ FIX: Added redis-tools — provides redis-cli needed by
#    worker entrypoint.sh to wait for Redis before starting Celery.
#    Without this, the wait loop fails silently and worker hangs.
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    postgresql-client \
    redis-tools \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# ── Working Directory ──────────────────────────────────────
WORKDIR /app

# ── Python Dependencies (built once, shared by api + worker) ──
COPY requirements.txt .

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --upgrade pip && \
    pip install -r requirements.txt && \
    pip install flower>=2.0.0 && \
    pip install flower>=2.0.0

# ── Common Application Code ───────────────────────────────
# These directories are used by both API and Worker
COPY celeryconfig.py /app/celeryconfig.py
COPY src/       /app/src/
COPY api/         /app/api/
COPY schemas/     /app/schemas/
COPY services/    /app/services/
COPY config/    /app/config/
COPY third-party/ /app/third-party/
