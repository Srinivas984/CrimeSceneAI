import logging
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile
from sqlmodel import Session

from backend.database.engine import engine
from backend.evidence.class_registry import evidence_classes_payload
from backend.schemas import DatasetCreate, DatasetDetailRead, DatasetRead, EvidenceClassRead
from backend.services.dataset_service import DatasetService
from backend.config.settings import MAX_DATASET_ARCHIVE_BYTES
from backend.api.dependencies import require_roles
from backend.models.user import User


router = APIRouter(prefix="/api/datasets", tags=["Datasets"])
logger = logging.getLogger("forensic.api.datasets")


async def _read_archive_limited(file: UploadFile) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while chunk := await file.read(1024 * 1024):
        total += len(chunk)
        if total > MAX_DATASET_ARCHIVE_BYTES:
            raise HTTPException(status_code=413, detail="Dataset archive exceeds the allowed size")
        chunks.append(chunk)
    return b"".join(chunks)


@router.get("")
def list_datasets(page: int | None = Query(default=None, ge=1), page_size: int = Query(default=25, ge=1, le=100), sort: str = Query(default="created_at"), order: str = Query(default="desc", pattern="^(asc|desc)$"), _user: User = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))):
    with Session(engine) as session:
        datasets, total = DatasetService.list_datasets(session, page, page_size, sort, order)
        if page is None:
            return datasets
        return {"success": True, "message": "Datasets retrieved", "data": datasets, "pagination": {"page": page, "page_size": page_size, "total": total, "pages": (total + page_size - 1) // page_size}, "errors": []}


@router.post("", response_model=DatasetDetailRead, status_code=201)
def create_dataset(payload: DatasetCreate, _user: User = Depends(require_roles("ADMIN", "INVESTIGATOR"))):
    with Session(engine) as session:
        try:
            return DatasetService.create_dataset(session, payload.name, payload.description, payload.format)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error


@router.post("/import", response_model=DatasetDetailRead, status_code=201)
async def import_dataset(
    file: Annotated[UploadFile, File(...)],
    name: Annotated[str | None, Form()] = None,
    description: Annotated[str | None, Form()] = None,
    dataset_format: Annotated[str | None, Form()] = None,
    _user: User = Depends(require_roles("ADMIN", "INVESTIGATOR")),
):
    archive_content = await _read_archive_limited(file)
    with Session(engine) as session:
        try:
            return DatasetService.import_dataset(
                session,
                file.filename or "dataset.zip",
                archive_content,
                name,
                description,
                dataset_format,
            )
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        except Exception:
            logger.exception("dataset_import_failed filename=%s", file.filename)
            raise HTTPException(status_code=500, detail="Dataset import failed") from None


@router.get("/evidence-classes", response_model=list[EvidenceClassRead])
def list_evidence_classes(_user: User = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))):
    return evidence_classes_payload()


@router.get("/{dataset_id}", response_model=DatasetDetailRead)
def get_dataset(dataset_id: str, _user: User = Depends(require_roles("ADMIN", "INVESTIGATOR", "VIEWER"))):
    with Session(engine) as session:
        dataset = DatasetService.get_dataset(session, dataset_id)
        if dataset is None:
            raise HTTPException(status_code=404, detail="Dataset not found")
        return dataset


@router.post("/{dataset_id}/validate", response_model=DatasetDetailRead)
def validate_dataset(dataset_id: str, _user: User = Depends(require_roles("ADMIN", "INVESTIGATOR"))):
    with Session(engine) as session:
        try:
            dataset = DatasetService.validate_dataset(session, dataset_id)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        if dataset is None:
            raise HTTPException(status_code=404, detail="Dataset not found")
        return dataset


@router.delete("/{dataset_id}", status_code=204)
def delete_dataset(dataset_id: str, _user: User = Depends(require_roles("ADMIN"))):
    with Session(engine) as session:
        if not DatasetService.delete_dataset(session, dataset_id):
            raise HTTPException(status_code=404, detail="Dataset not found")
    return Response(status_code=204)
