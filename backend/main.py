"""
NetSage AI — Main FastAPI Application
Revised AI-First Development Architecture
Evidence-Driven Conversational Cisco Packet Tracer Troubleshooting Assistant
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.config import get_settings
from .database.database import init_db, seed_cases_from_csv, seed_responsible_ai_corrections
from .api.chat import router as chat_router
from .api.evidence import router as evidence_router
from .api.diagnosis import router as diagnosis_router, cases_diag_router
from .api.review import router as review_router
from .api.verification import router as verification_router
from .api.dashboard import router as dashboard_router
from .api.suggest import router as suggest_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    os.makedirs(os.path.dirname(settings.resolved_db_path()), exist_ok=True)

    init_db(settings.resolved_db_path())
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    csv_path = os.path.join(root_dir, "data", "cases.csv")
    seeded = seed_cases_from_csv(csv_path, settings.resolved_db_path())
    seed_responsible_ai_corrections(settings.resolved_db_path())

    print(f"\n{'='*60}")
    print(f"  NetSage AI — AI-First Architecture v3.0.0")
    print(f"  DB:     {settings.resolved_db_path()}")
    print(f"  Gemini: {'[OK] active' if settings.is_gemini_configured() else '[--] fallback mode'}")
    print(f"  Cases:  {seeded} benchmark cases initialized")
    print(f"{'='*60}\n")
    yield
    print("[NetSage AI] Server shutdown.")


settings = get_settings()

app = FastAPI(
    title="NetSage AI API",
    description="Evidence-Driven Conversational Network Troubleshooting Assistant for Cisco Packet Tracer",
    version="3.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Register API Routers ──────────────────────────────────────────────────
app.include_router(chat_router)
app.include_router(evidence_router)
app.include_router(diagnosis_router)
app.include_router(cases_diag_router)
app.include_router(review_router)
app.include_router(verification_router)
app.include_router(dashboard_router)
app.include_router(suggest_router)


@app.get("/")
@app.get("/api/health")
def health_check():
    s = get_settings()
    return {
        "status": "healthy",
        "service": "NetSage AI Assistant Backend",
        "version": "3.0.0",
        "architecture": "AI-First Conversational Agent with Internal Deterministic Validation",
        "gemini_configured": s.is_gemini_configured(),
        "gemini_model": s.gemini_model,
        "endpoints": [
            "POST /api/chat/start",
            "POST /api/chat/message",
            "POST /api/evidence",
            "POST /api/analysis/next-question",
            "POST /api/analysis/diagnose",
            "GET /api/cases/{id}",
            "POST /api/cases/{id}/review",
            "POST /api/cases/{id}/verification",
            "GET /api/dashboard/summary"
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=settings.port, reload=True)
