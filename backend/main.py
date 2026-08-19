"""
CompAI Analyzer — FastAPI Application Entry Point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import settings
from app.database.mongodb import connect_db, close_db
from app.utils.logger import get_logger

from app.api.routes.auth import router as auth_router
from app.api.routes.analysis import router as analysis_router
from app.api.routes.chat import router as chat_router
from app.api.routes.reports import router as reports_router

logger = get_logger(__name__)

# ─── App factory ──────────────────────────────────────────────────────────────

app = FastAPI(
    title="CompAI Analyzer",
    description="AI-powered Competitor Analysis & RAG Chat Platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─── CORS ─────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Lifecycle ────────────────────────────────────────────────────────────────

@app.on_event("startup")
async def startup():
    logger.info("Starting %s [%s]", settings.app_name, settings.app_env)
    await connect_db()
    logger.info("Application ready")


@app.on_event("shutdown")
async def shutdown():
    await close_db()
    logger.info("Application shut down")

# ─── Routers ──────────────────────────────────────────────────────────────────

app.include_router(auth_router)
app.include_router(analysis_router)
app.include_router(chat_router)
app.include_router(reports_router)

# ─── Health check ─────────────────────────────────────────────────────────────

@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok", "app": settings.app_name, "env": settings.app_env}


@app.get("/", tags=["Health"])
async def root():
    return {"message": "CompAI Analyzer API is running. Visit /docs for API reference."}
