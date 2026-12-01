import logging
import shutil
import subprocess
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.api.cases import router as cases_router
from backend.api.upload import router as upload_router
from backend.api.auth import router as auth_router
from backend.api.assets import router as protected_assets_router
from backend.api.jobs import router as jobs_router
from backend.api.intelligence import router as intelligence_router
from backend.api.investigator import router as investigator_router
from backend.api.datasets import router as datasets_router
from backend.api.reconstruction_intelligence import router as reconstruction_intelligence_router
from backend.api.injury_analysis import router as injury_analysis_router
from backend.api.analytics import router as analytics_router
from backend.api.scene import router as scene_router
from backend.api.demo_scene import router as demo_scene_router
from backend.api.coverage_scene import router as coverage_scene_router
from backend.database.engine import create_database
from backend.config.settings import (
    DATABASE_DIRECTORY,
    POINT_CLOUD_DIRECTORY,
    PROCESSED_DIRECTORY,
    RAW_DIRECTORY,
    get_colmap_executable,
    get_cors_origins,
)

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

create_database()

app.include_router(upload_router)
app.include_router(cases_router)
app.include_router(auth_router)
app.include_router(protected_assets_router)
app.include_router(jobs_router)
app.include_router(intelligence_router)
app.include_router(investigator_router)
app.include_router(datasets_router)
app.include_router(reconstruction_intelligence_router)
app.include_router(injury_analysis_router)
app.include_router(analytics_router)
app.include_router(scene_router)
app.include_router(demo_scene_router)
app.include_router(coverage_scene_router)


@app.get("/")
def root():
    return {
        "message": "Forensic Intelligence Platform API"
    }


def _colmap_health() -> dict[str, object]:
    """Verify the executable, rather than inferring readiness from old artifacts."""
    try:
        configured = get_colmap_executable()
    except RuntimeError as error:
        return {"status": "degraded", "readiness": "DEGRADED", "configured": False, "executable": None, "detail": str(error)}

    executable = shutil.which(configured) or (configured if Path(configured).is_file() else None)
    if not executable:
        return {"status": "unhealthy", "readiness": "UNAVAILABLE", "configured": True, "executable": configured, "detail": "COLMAP executable could not be resolved"}
    try:
        result = subprocess.run([executable, "-h"], capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.SubprocessError) as error:
        return {"status": "unhealthy", "readiness": "UNAVAILABLE", "configured": True, "executable": executable, "detail": str(error)}
    if result.returncode != 0:
        return {"status": "unhealthy", "readiness": "UNAVAILABLE", "configured": True, "executable": executable, "detail": result.stderr.strip() or "COLMAP could not be invoked"}
    version = (result.stdout or result.stderr).strip().splitlines()[0] if (result.stdout or result.stderr).strip() else "COLMAP available"
    return {"status": "healthy", "readiness": "READY", "configured": True, "executable": executable, "version": version}


@app.get("/health")
def health():
    database_status = {"status": "healthy"}
    storage_status = {"status": "healthy"}
    try:
        for directory in (DATABASE_DIRECTORY, RAW_DIRECTORY, PROCESSED_DIRECTORY, POINT_CLOUD_DIRECTORY):
            directory.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        storage_status = {"status": "unhealthy", "detail": str(error)}
    colmap = _colmap_health()
    components = {"database": database_status, "storage": storage_status, "colmap": colmap}
    overall = "healthy" if all(item["status"] == "healthy" for item in components.values()) else "degraded"
    return {"status": overall, "components": components}
