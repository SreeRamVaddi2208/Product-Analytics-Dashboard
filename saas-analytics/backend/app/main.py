from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.pipeline.scheduler import scheduler, start_scheduler
from app.pipeline.webhook_handler import router as webhook_router
from app.routers import auth, kpi, pipeline, sse, export
from app.utils.logger import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    start_scheduler()
    yield
    scheduler.shutdown()


app = FastAPI(
    title="StreamView OTT Analytics API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(kpi.router)
app.include_router(pipeline.router)
app.include_router(webhook_router)
app.include_router(sse.router)
app.include_router(export.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
