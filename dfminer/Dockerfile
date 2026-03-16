# ═══════════════════════════════════════════════════════════
# DFMiner — Oracle Fusion Cloud SQL Query Tool
# Extends: dasm-base (shared Python + system deps)
# Used for both API server and Celery worker
# ═══════════════════════════════════════════════════════════

FROM dasm-base:latest

WORKDIR /app/dfminer
ENV PYTHONPATH=/app/dfminer

LABEL description="DFMiner - Unearth Your Fusion Data"

# ── Copy DFMiner code ────────────────────────────────────
COPY main.py /app/dfminer/main.py
COPY celeryconfig.py /app/dfminer/celeryconfig.py
COPY src/ /app/dfminer/src/
COPY alembic.ini /app/dfminer/alembic.ini
COPY migrations/ /app/dfminer/migrations/

# ── Extra deps (if any) ─────────────────────────────────
COPY requirements.txt /app/dfminer/requirements.txt
RUN pip install --no-cache-dir -r /app/dfminer/requirements.txt 2>/dev/null || true

# ── Entrypoints ────────────────────────────────────────
COPY entrypoint.sh /app/dfminer/entrypoint.sh
COPY worker_entrypoint.sh /app/dfminer/worker_entrypoint.sh
RUN sed -i 's/\r$//' /app/dfminer/entrypoint.sh \
    && sed -i 's/\r$//' /app/dfminer/worker_entrypoint.sh \
    && chmod +x /app/dfminer/entrypoint.sh \
    && chmod +x /app/dfminer/worker_entrypoint.sh

# ── Health Check ─────────────────────────────────────────
HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD curl -f http://localhost:8001/api/dfminer/health || exit 1

EXPOSE 8001

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
