import logging
import shutil
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.cases import router as cases_router
from backend.api.upload import router as upload_router
from backend.api.datasets import router as datasets_router
from backend.api.intelligence import router as intelligence_router
from backend.api.investigator import router as investigator_router
from backend.api.reconstruction_intelligence import router as reconstruction_intelligence_router
from backend.config.settings import POINT_CLOUD_DIRECTORY, PROCESSED_DIRECTORY, get_cors_origins
from backend.config.settings import DATA_DIRECTORY, JWT_SECRET_KEY, get_colmap_executable
from backend.database.engine import engine
from sqlalchemy import text
from backend.api.auth import router as auth_router
from backend.api.assets import router as assets_router
from backend.api.jobs import router as jobs_router
from backend.api.analytics import router as analytics_router
from backend.jobs.manager import job_manager

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

app = FastAPI(
    title="Forensic Intelligence Platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

PROCESSED_DIRECTORY.mkdir(parents=True, exist_ok=True)
POINT_CLOUD_DIRECTORY.mkdir(parents=True, exist_ok=True)
app.include_router(auth_router)
app.include_router(assets_router)
app.include_router(jobs_router)
app.include_router(analytics_router)
app.include_router(upload_router)
app.include_router(cases_router)
app.include_router(datasets_router)
app.include_router(intelligence_router)
app.include_router(investigator_router)
app.include_router(reconstruction_intelligence_router)


@app.on_event("startup")
def recover_processing_jobs() -> None:
    job_manager.recover()


@app.on_event("shutdown")
def stop_processing_jobs() -> None:
    job_manager.shutdown()


@app.get("/")
def root():
    return {
        "message": "Forensic Intelligence Platform API"
    }


@app.get("/health")
def health():
    components = {}
    try:
        with engine.begin() as connection:
            connection.execute(text("SELECT 1"))
            connection.execute(text("DROP TABLE IF EXISTS health_write_check"))
            connection.execute(text("CREATE TEMP TABLE health_write_check (value INTEGER)"))
            connection.execute(text("INSERT INTO health_write_check (value) VALUES (1)"))
        components["database"] = {"status": "healthy"}
    except Exception as error:
        components["database"] = {"status": "unhealthy", "detail": str(error)}
    try:
        from backend.detection.detector import model
        components["yolo"] = {"status": "healthy" if model is not None else "unhealthy"}
    except Exception as error:
        components["yolo"] = {"status": "unhealthy", "detail": str(error)}
    try:
        executable = get_colmap_executable()
        components["colmap"] = {"status": "healthy" if shutil.which(executable) or Path(executable).is_file() else "unhealthy", "configured": True}
    except RuntimeError:
        components["colmap"] = {"status": "degraded", "configured": False}
    try:
        for directory in (DATA_DIRECTORY, PROCESSED_DIRECTORY, POINT_CLOUD_DIRECTORY):
            directory.mkdir(parents=True, exist_ok=True)
        components["storage"] = {"status": "healthy"}
    except Exception as error:
        components["storage"] = {"status": "unhealthy", "detail": str(error)}
    components["configuration"] = {"status": "healthy" if JWT_SECRET_KEY else "degraded", "jwt_configured": bool(JWT_SECRET_KEY)}
    overall = "healthy" if all(component["status"] == "healthy" for component in components.values() if component is not components["colmap"]) else "degraded"
    return {"status": overall, "components": components}
