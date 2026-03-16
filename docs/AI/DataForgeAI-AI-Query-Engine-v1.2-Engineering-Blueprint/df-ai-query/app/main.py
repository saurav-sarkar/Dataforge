from fastapi import FastAPI
from app.core.logging import configure_logging
from app.api.routes_ai import router as ai_router

configure_logging()

app = FastAPI(
    title="DataForge AI Query Engine™",
    version="1.2.0",
    description="DFMiner final-phase AI SQL service (generate, validate, execute, explain, train).",
)

@app.get("/health")
def health():
    return {"status": "ok", "service": "df-ai-query", "version": "1.2.0"}

app.include_router(ai_router)
