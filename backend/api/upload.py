import logging
from typing import Annotated

from anyio import to_thread
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlmodel import Session

from backend.database.engine import engine
from backend.schemas import UploadResponse
from backend.services.case_service import CaseService
from backend.services.upload_service import ValidatedUpload, store_upload_intake, validate_uploads
from backend.jobs.manager import job_manager
from backend.jobs.service import create_job
from backend.api.dependencies import require_roles
from backend.models.user import User
from backend.config.settings import MAX_UPLOAD_FILE_BYTES

router = APIRouter(
    prefix="/api",
    tags=["Upload"],
)

logger = logging.getLogger("forensic.api.upload")


@router.post("/upload", response_model=UploadResponse, status_code=201)
async def upload_images(
    files: Annotated[list[UploadFile], File(...)],
    _user: User = Depends(require_roles("ADMIN", "INVESTIGATOR")),
):
    uploads = []
    for file in files:
        chunks: list[bytes] = []
        total = 0
        while chunk := await file.read(1024 * 1024):
            total += len(chunk)
            if total > MAX_UPLOAD_FILE_BYTES:
                raise HTTPException(status_code=413, detail=f"{file.filename or 'upload'}: file exceeds the {MAX_UPLOAD_FILE_BYTES // 1024 // 1024} MB limit")
            chunks.append(chunk)
        content = b"".join(chunks)
        uploads.append(ValidatedUpload(
            original_name=file.filename or "unnamed-image",
            content_type=file.content_type or "",
            content=content,
        ))

    try:
        validate_uploads(uploads)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    def run_upload():
        with Session(engine) as session:
            case = store_upload_intake(session, uploads)
            job = create_job(session, case.id)
            # Do not return ORM instances outside their session: SQLAlchemy expires
            # them on commit and the response path must remain safe for async intake.
            return {"case_id": case.id, "job_id": job.id}

    try:
        result = await to_thread.run_sync(run_upload)
    except Exception:
        logger.exception("upload_processing_failed files=%s", len(uploads))
        raise HTTPException(status_code=500, detail="Evidence processing failed") from None

    job_manager.enqueue(result["job_id"])
    return UploadResponse(
        message="Upload accepted for processing",
        case_id=result["case_id"],
        images_uploaded=len(uploads),
        detections=[],
        reconstruction=None,
        job_id=result["job_id"],
    )
