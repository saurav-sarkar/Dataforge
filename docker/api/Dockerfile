# ═══════════════════════════════════════════════════════════
# DataForge AI — API Server
# Extends: dasm-base (shared Python + system deps)
# ═══════════════════════════════════════════════════════════

FROM dasm-base:latest

WORKDIR /app
ENV PYTHONPATH=/app

LABEL description="DataForge AI - DASM API Server"

COPY src/ /app/src/

# ── API-Specific Files ─────────────────────────────────────
# main.py is the FastAPI entry point (uvicorn main:app)
COPY main.py /app/main.py

# celeryconfig.py is only needed by worker/flower
COPY celeryconfig.py /app/celeryconfig.py

# alembic.ini + migrations are only needed by API (runs alembic on startup)
COPY alembic.ini /app/alembic.ini
COPY migrations/ /app/migrations/

# Copy entrypoint script (handles migrations + seed data)
COPY docker/api/entrypoint.sh /app/docker/api/entrypoint.sh
RUN sed -i 's/\r$//' /app/docker/api/entrypoint.sh \
    && chmod +x /app/docker/api/entrypoint.sh

# ── Health Check ───────────────────────────────────────────
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# ── Ports ──────────────────────────────────────────────────
EXPOSE 8000 9090

# ── Default Command (overridden by docker-compose entrypoint) ──
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
