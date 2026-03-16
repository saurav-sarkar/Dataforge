# ═══════════════════════════════════════════════════════════
# DFSecure — Oracle Fusion Security Manager
# Extends: dasm-base (shared Python + system deps)
# Used for both API server and Celery worker
# ═══════════════════════════════════════════════════════════

FROM dasm-base:latest

WORKDIR /app/dfsecure
ENV PYTHONPATH=/app/dfsecure

LABEL description="DFSecure - Secure Your Fusion Access"

# ── Copy DFSecure code ────────────────────────────────────
COPY main.py /app/dfsecure/main.py
COPY celeryconfig.py /app/dfsecure/celeryconfig.py
COPY src/ /app/dfsecure/src/
COPY alembic.ini /app/dfsecure/alembic.ini
COPY migrations/ /app/dfsecure/migrations/
COPY seed_data/ /app/dfsecure/seed_data/

# ── Extra deps (if any) ─────────────────────────────────
COPY requirements.txt /app/dfsecure/requirements.txt
RUN pip install --no-cache-dir -r /app/dfsecure/requirements.txt 2>/dev/null || true

# ── Entrypoints ────────────────────────────────────────
COPY entrypoint.sh /app/dfsecure/entrypoint.sh
COPY worker_entrypoint.sh /app/dfsecure/worker_entrypoint.sh
RUN sed -i 's/\r$//' /app/dfsecure/entrypoint.sh \
    && sed -i 's/\r$//' /app/dfsecure/worker_entrypoint.sh \
    && chmod +x /app/dfsecure/entrypoint.sh \
    && chmod +x /app/dfsecure/worker_entrypoint.sh

# ── Health Check ─────────────────────────────────────────
HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD curl -f http://localhost:8002/api/dfsecure/health || exit 1

EXPOSE 8002

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8002"]
