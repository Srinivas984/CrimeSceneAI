import logging
import time
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlmodel import Session

from backend.database.engine import engine
from backend.schemas import UploadResponse
from backend.config.settings import MAX_REQUEST_BYTES, MAX_UPLOAD_FILE_BYTES, MAX_UPLOAD_FILES
from backend.services.upload_service import ValidatedUpload, store_upload_intake, validate_uploads
from backend.jobs.manager import job_manager
from backend.jobs.service import create_job
from backend.services.evaluation_service import EvaluationService
from backend.api.dependencies import require_roles
from backend.models.user import User

router = APIRouter(
    prefix="/api",
    tags=["Upload"],
)

logger = logging.getLogger("forensic.api.upload")


async def _read_limited(file: UploadFile, limit: int) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while chunk := await file.read(1024 * 1024):
        total += len(chunk)
        if total > limit:
            raise ValueError(f"{file.filename or 'upload'}: file exceeds the allowed size")
        chunks.append(chunk)
    return b"".join(chunks)


@router.post("/upload", response_model=UploadResponse, status_code=201)
async def upload_images(
    files: Annotated[list[UploadFile], File(...)],
    _user: User = Depends(require_roles("ADMIN", "INVESTIGATOR")),
):
    intake_started = time.perf_counter()
    if len(files) > MAX_UPLOAD_FILES:
        raise HTTPException(status_code=422, detail=f"A maximum of {MAX_UPLOAD_FILES} images may be uploaded at once")
    uploads = []
    request_total = 0
    for file in files:
        try:
            content = await _read_limited(file, MAX_UPLOAD_FILE_BYTES)
        except ValueError as error:
            raise HTTPException(status_code=413, detail=str(error)) from error
        request_total += len(content)
        if request_total > MAX_REQUEST_BYTES:
            raise HTTPException(status_code=413, detail="Upload request exceeds the allowed total size")
        uploads.append(ValidatedUpload(
            original_name=file.filename or "unnamed-image",
            content_type=file.content_type or "",
            content=content,
        ))

    try:
        validate_uploads(uploads)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    try:
        with Session(engine) as session:
            case = store_upload_intake(session, uploads)
            job = create_job(session, case.id)
            EvaluationService.record_upload_duration(session, case.id, time.perf_counter() - intake_started)
            case_id = case.id
            job_id = job.id
            job_status = job.status
        job_manager.enqueue(job_id)
    except Exception:
        logger.exception("upload_intake_failed files=%s", len(uploads))
        raise HTTPException(status_code=500, detail="Evidence intake failed") from None

    return UploadResponse(
        message="Evidence accepted and processing queued",
        case_id=case_id,
        images_uploaded=len(uploads),
        detections=[],
        reconstruction=None,
        job_id=job_id,
        job_status=job_status,
    )
