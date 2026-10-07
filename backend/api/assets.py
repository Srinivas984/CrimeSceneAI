from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlmodel import Session

from backend.api.dependencies import require_roles
from backend.config.settings import POINT_CLOUD_DIRECTORY, PROCESSED_DIRECTORY, RAW_DIRECTORY
from backend.database.engine import engine
from backend.models.user import User
from backend.repositories.case_repository import CaseRepository


router = APIRouter(prefix="/api/assets", tags=["Protected assets"])
read_access = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))


def _safe_file(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    if root.resolve() not in candidate.parents or not candidate.is_file():
        raise HTTPException(status_code=404, detail="Asset not found")
    return candidate


@router.get("/processed/{filename}")
def processed_image(filename: str, _user: User = read_access):
    return FileResponse(_safe_file(PROCESSED_DIRECTORY, filename))


@router.get("/point-clouds/{case_id}/fused.ply")
def point_cloud(case_id: str, _user: User = read_access):
    try:
        path = _safe_file(POINT_CLOUD_DIRECTORY, f"{case_id}/fused.ply")
    except HTTPException:
        # Imported cases retain their original cloud in the case's dense directory.
        # Resolve only this fixed, protected location; never trust a database URL.
        path = _safe_file(RAW_DIRECTORY, f"{case_id}/dense/fused.ply")
    return FileResponse(path, media_type="application/octet-stream")


@router.get("/cases/{case_id}/images/{image_id}/raw")
def raw_image(case_id: str, image_id: str, _user: User = read_access):
    with Session(engine) as session:
        image = next((item for item in CaseRepository.get_images(session, case_id) if item.id == image_id), None)
        if image is None:
            raise HTTPException(status_code=404, detail="Evidence image not found")
        return FileResponse(_safe_file(RAW_DIRECTORY, f"{case_id}/{Path(image.file_path).name}"), media_type=image.file_type)
