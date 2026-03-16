# ═══════════════════════════════════════════════════════════
# DataForge AI — Celery Worker
# Extends: dasm-base (shared Python + system deps)
# ═══════════════════════════════════════════════════════════

FROM dasm-base:latest

LABEL description="DataForge AI - DASM Celery Worker"

# ── Worker-Specific Files ──────────────────────────────────
# celeryconfig.py is only needed by worker/flower
COPY celeryconfig.py /app/celeryconfig.py

# Copy worker entrypoint script (health checks + startup)
COPY docker/worker/entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

# ── Entrypoint ─────────────────────────────────────────────
ENTRYPOINT ["/app/entrypoint.sh"]

# ── Default Command ────────────────────────────────────────
CMD ["celery", "-A", "src.workers.celery_app", "worker", "--loglevel=info"]
