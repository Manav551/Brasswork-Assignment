"""FastAPI application entrypoint for Brasswork Makerspace."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import analytics, applications, decisions, exports, pipeline
from app.database.session import init_db
from app.services.dataset_store import get_dataset_store


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    get_dataset_store().ensure_loaded()
    yield


app = FastAPI(
    title="Brasswork Makerspace | Application Review API",
    version="1.0.0",
    description="AI-assisted application review and human decision support platform.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register exports before decisions/{application_id}/history so /export is matched first
app.include_router(exports.router)
app.include_router(decisions.router)
app.include_router(applications.router)
app.include_router(analytics.router)
app.include_router(pipeline.router)


@app.get("/api/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "brasswork-makerspace-api"}
