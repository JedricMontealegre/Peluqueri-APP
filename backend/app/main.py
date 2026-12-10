import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import SessionLocal
from app.seed import run_seeders
from app.services.calendar_worker import start_calendar_worker

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Poblar datos iniciales (Servicios + Usuarios de prueba)
    db = SessionLocal()
    try:
        run_seeders(db)
    finally:
        db.close()
    stop_worker = start_calendar_worker()
    yield
    if stop_worker:
        stop_worker.set()

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# Permitir peticiones desde el Frontend React
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health", tags=["System"])
def health_check():
    return {"status": "ok", "service": "Peluqueri-APP Backend"}

from app.controllers import (
    auth_controller,
    hairdresser_controller,
    admin_controller,
    schedule_controller,
    booking_controller,
    service_admin_controller,
)

app.include_router(auth_controller.router, prefix=settings.API_V1_STR)
app.include_router(hairdresser_controller.router, prefix=settings.API_V1_STR)
app.include_router(admin_controller.router, prefix=settings.API_V1_STR)
app.include_router(schedule_controller.router, prefix=settings.API_V1_STR)
app.include_router(booking_controller.router, prefix=settings.API_V1_STR)
app.include_router(service_admin_controller.router, prefix=settings.API_V1_STR)