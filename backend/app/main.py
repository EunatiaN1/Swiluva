from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import SessionLocal, init_db
from app.routers import admin, analytics, auth, conversation, farms, feed, localisation, tools, weather, webhooks
from app.services.seed_service import seed_all


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_all(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Swiluva — Unified Climate Intelligence Assistant API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(localisation.router)
app.include_router(weather.router)
app.include_router(farms.router)
app.include_router(feed.router)
app.include_router(tools.router)
app.include_router(conversation.router)
app.include_router(webhooks.router)
app.include_router(analytics.router)
app.include_router(admin.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "swiluva-backend"}
